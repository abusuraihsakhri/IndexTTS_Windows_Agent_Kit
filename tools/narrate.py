"""Sequential IndexTTS 2.5 runner. No training or remote voice upload."""
import argparse, hashlib, json, re, time, wave, sys, os, math
from pathlib import Path

PRESETS = Path(__file__).resolve().parents[1] / 'config' / 'presets.json'

def read_json(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write_json(path, obj):
    temp = path.with_suffix(path.suffix + '.tmp')
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding='utf-8')
    temp.replace(path)

def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()

def split_script(text, max_chars):
    # Preserve all non-whitespace text, grouping sentences within paragraphs.
    # Do not split within a word or discard punctuation.
    result = []
    for paragraph in re.split(r'\n\s*\n', text.strip()):
        sentences = re.split(r'(?<=[.!?])\s+', ' '.join(paragraph.split()))
        current = ''
        for sentence in sentences:
            if not sentence: continue
            if current and len(current + ' ' + sentence) > max_chars:
                result.append(current); current = ''
            if len(sentence) > max_chars:
                for word in sentence.split():
                    if current and len(current + ' ' + word) > max_chars:
                        result.append(current); current = ''
                    current = (current + ' ' + word).strip()
            else:
                current = (current + ' ' + sentence).strip()
        if current: result.append(current)
    if ' '.join(' '.join(result).split()) != ' '.join(text.split()):
        raise ValueError('Segmentation changed source text')
    return result

def wav_info(path):
    with wave.open(str(path), 'rb') as w:
        p = (w.getnchannels(), w.getsampwidth(), w.getframerate())
        n = w.getnframes()
        data = w.readframes(n)
        if n <= 0 or len(data) != n*p[0]*p[1] or not any(data):
            raise ValueError(f'Invalid or silent WAV: {path}')
        if p[:2] != (1,2): raise ValueError(f'Expected mono PCM16: {path}')
        return p, n, data

def merge(paths, target, pause_ms):
    params = None; offset = 0; timeline = []
    temp = target.with_suffix('.partial.wav')
    with wave.open(str(temp), 'wb') as out:
        for i, path in enumerate(paths):
            p, n, data = wav_info(path)
            if params is None:
                params = p; out.setnchannels(p[0]); out.setsampwidth(p[1]); out.setframerate(p[2])
            if p != params: raise ValueError('Incompatible WAV formats')
            if i:
                silence = round(p[2] * pause_ms / 1000)
                out.writeframesraw(b'\0' * silence * p[0] * p[1]); offset += silence
            timeline.append({'id':i+1,'start_sample':offset,'end_sample':offset+n,'start_s':offset/p[2],'end_s':(offset+n)/p[2]})
            out.writeframesraw(data); offset += n
    temp.replace(target)
    return timeline, offset/params[2]

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--job',type=Path,required=True)
    parser.add_argument('--model-dir',type=Path,required=True)
    parser.add_argument('--regenerate',type=int,action='append',default=[])
    parser.add_argument('--plan-only',action='store_true')
    args = parser.parse_args()
    job = args.job.resolve(); base = job.parent; cfg = read_json(job); presets = read_json(PRESETS)
    voice = (base / cfg['voice']).resolve(); output = (base / cfg['output']).resolve()
    if 'segments' in cfg:
        segments = cfg['segments']
    else:
        text = (base / cfg['script']).read_text(encoding='utf-8-sig')
        segments = [{'text':t,'preset':cfg.get('preset','neutral')} for t in split_script(text,int(cfg.get('max_chars',300)))]
    if not segments: raise ValueError('No narration segments')
    tokens=int(cfg.get('max_tokens',80)); pause=int(cfg.get('pause_ms',220)); lang=cfg.get('lang','EN')
    if not 20<=tokens<=200 or not 0<=pause<=3000: raise ValueError('Invalid token or pause setting')
    if lang not in ('EN','ZH','JA','ES','AR'): raise ValueError('Unsupported language; confirm upstream language codes')
    if any(i<1 or i>len(segments) for i in args.regenerate): raise ValueError('Invalid regenerate ID')
    plans=[]
    for s in segments:
        if not isinstance(s['text'],str) or not s['text'].strip(): raise ValueError('Empty segment')
        p=dict(presets[s.get('preset',cfg.get('preset','neutral'))]); p.update({k:s[k] for k in ('vector','alpha','duration_factor') if k in s})
        if not 0<=p['alpha']<=1 or not 0.8<=p['duration_factor']<=1.2: raise ValueError('Invalid emotion intensity or duration factor')
        v=p['vector']
        if v is not None and (len(v)!=8 or any(not isinstance(x,(float,int)) or not math.isfinite(x) or not 0<=x<=1 for x in v) or sum(v)>0.800001): raise ValueError('Invalid emotion vector')
        ref=s.get('emotion_audio')
        if ref:
            p['vector']=None; p['emotion_audio']=str((base/ref).resolve())
        plans.append({'text':s['text'],'settings':p})
    if args.plan_only:
        print(json.dumps(plans,ensure_ascii=False,indent=2)); return
    if not voice.is_file(): raise FileNotFoundError(voice)
    import torch
    if not torch.cuda.is_available() or not torch.cuda.is_bf16_supported(): raise RuntimeError('CUDA BF16 required by this baseline')
    sys.path.insert(0,str(args.model_dir.resolve().parent))
    from indextts.infer_v2_5 import IndexTTS2
    output.mkdir(parents=True,exist_ok=True); folder=output/'segments'; folder.mkdir(exist_ok=True)
    # Fingerprint model checkpoint files once per run; resume only matching inputs.
    model_dir=args.model_dir.resolve()
    model_fingerprint={str(p.relative_to(model_dir)):digest(p) for p in sorted(model_dir.glob('*')) if p.is_file() and p.suffix in ('.pth','.pt','.yaml','.tiktoken')}
    import subprocess
    commit=subprocess.check_output(['git','-C',str(model_dir.parent),'rev-parse','HEAD'],text=True).strip()
    voice_hash=digest(voice); old_path=output/'segment_cache.json'; old=read_json(old_path) if old_path.exists() else {}
    cache={}; files=[]; records=[]; pending=[]
    # Invalidate the published completion manifest before starting a new batch.
    (output/'COMPLETE.json').unlink(missing_ok=True)
    for i, plan in enumerate(plans,1):
        p=plan['settings']; ref_hash=digest(Path(p['emotion_audio'])) if p.get('emotion_audio') else None
        key=hashlib.sha256(json.dumps([plan,voice_hash,ref_hash,model_fingerprint,commit,tokens,lang],sort_keys=True).encode()).hexdigest()
        path=folder/f'{i:04d}.wav'; files.append(path); valid=False
        entry=old.get(str(i),{})
        if i not in args.regenerate and entry.get('key')==key and path.exists():
            try: wav_info(path); valid=digest(path)==entry.get('wav_sha256')
            except (ValueError,wave.Error,EOFError): pass
        if valid: cache[str(i)]=entry
        else: pending.append((i,plan,key,path))
        records.append({'id':i,'text':plan['text'],'settings':p,'reused':valid})
    # Save reusable entries; preserve other valid entries as segments are generated.
    write_json(old_path,cache)
    started=time.perf_counter(); peak_alloc=peak_reserved=0; load_s=0
    if pending:
        torch.cuda.reset_peak_memory_stats(); t0=time.perf_counter()
        tts=IndexTTS2(cfg_path=str(model_dir/'config.yaml'),model_dir=str(model_dir),device='cuda:0',use_bf16=True,use_cuda_kernel=False,use_deepspeed=False,use_qwen_emo=False,use_accel=False,use_torch_compile=False)
        torch.cuda.synchronize(); load_s=time.perf_counter()-t0
        for i,plan,key,path in pending:
            p=plan['settings']; temp=path.with_suffix('.partial.wav'); temp.unlink(missing_ok=True)
            t0=time.perf_counter()
            tts.infer(spk_audio_prompt=str(voice),text=plan['text'],lang=lang,output_path=str(temp),emo_vector=p['vector'],emo_audio_prompt=p.get('emotion_audio'),emo_alpha=p['alpha'],duration_factor=p['duration_factor'],use_random=False,max_text_tokens_per_segment=tokens,verbose=True)
            torch.cuda.synchronize(); elapsed=time.perf_counter()-t0
            _,n,_=wav_info(temp); temp.replace(path)
            with wave.open(str(path),'rb') as w: audio_s=n/w.getframerate()
            cache[str(i)]={'key':key,'wav_sha256':digest(path),'seconds':elapsed,'audio_seconds':audio_s}
            write_json(old_path,cache)
            print(f'Segment {i}: {elapsed:.2f}s generation, {audio_s:.2f}s audio',flush=True)
        peak_alloc=torch.cuda.max_memory_allocated(); peak_reserved=torch.cuda.max_memory_reserved()
    timeline,duration=merge(files,output/'narration.wav',pause)
    for record,timing in zip(records,timeline): record.update(timing)
    write_json(output/'timestamps.json',{'duration_s':duration,'segments':records})
    gen_s=sum(cache[str(i)]['seconds'] for i,_,_,_ in pending); gen_audio=sum(cache[str(i)]['audio_seconds'] for i,_,_,_ in pending)
    write_json(output/'benchmark.json',{'generated_segments':len(pending),'reused_segments':len(plans)-len(pending),'model_load_s':load_s,'generation_s':gen_s,'generated_audio_s':gen_audio,'rtf':gen_s/gen_audio if gen_audio else None,'peak_torch_allocated_bytes':peak_alloc,'peak_torch_reserved_bytes':peak_reserved,'wall_s_excluding_plan':time.perf_counter()-started,'note':'PyTorch allocator peaks are not total device VRAM; measure nvidia-smi separately.'})
    write_json(output/'COMPLETE.json',{'segments':len(plans),'wav_sha256':digest(output/'narration.wav'),'status':'generated_not_listening_or_asr_verified','upstream_commit':commit})
    print(output/'narration.wav')

if __name__=='__main__': main()
