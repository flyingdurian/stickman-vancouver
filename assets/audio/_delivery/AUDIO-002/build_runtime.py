"""Generate proposed AUDIO-002 derivatives from the exact AUDIO-001 archive.
Usage: python build_runtime.py ORIGINAL.zip OUTPUT_ROOT
Requires Python 3, numpy, soundfile, ffmpeg with libopus.
"""
import hashlib, io, json, pathlib, subprocess, sys, zipfile
import numpy as np
import soundfile as sf

ZIP_SHA = '638926e335bdc75a2eb06507ee35c96ba0e529c697d3f01ca1e99fbe5315a46d'
BASE = pathlib.Path('assets/audio/runtime/v0.3')
sha = lambda b: hashlib.sha256(b).hexdigest()
def build(source, root):
    assert sha(source.read_bytes()) == ZIP_SHA, 'Wrong original archive'
    rows = []
    with zipfile.ZipFile(source) as z:
        assert z.testzip() is None
        for name in sorted(z.namelist()):
            if not name.endswith('/manifest.json'): continue
            for a in json.loads(z.read(name))['assets']:
                raw = z.read(a['source_path'])
                assert sha(raw) == a['sha256']
                x, sr = sf.read(io.BytesIO(raw), dtype='float64', always_2d=True)
                assert (sr, *x.shape) == (48000, a['frames'], a['channels'])
                # Stereo beds use Opus; mono point sources and UI remain sample-exact PCM16.
                rel = BASE / pathlib.Path(a['source_path']).parent.name / (pathlib.Path(a['source_path']).stem + ('.opus' if a['channels']==2 else '.wav'))
                p = root / rel; p.parent.mkdir(parents=True, exist_ok=True)
                if a['channels']==2:
                    subprocess.run(['ffmpeg','-v','error','-y','-i','pipe:0','-map_metadata','-1','-c:a','libopus','-b:a','96k','-vbr','on','-application','audio','-f','opus',str(p)],input=raw,check=True)
                    decoded = subprocess.check_output(['ffmpeg','-v','error','-i',str(p),'-f','f32le','-acodec','pcm_f32le','-'])
                    y = np.frombuffer(decoded,dtype='<f4').reshape(-1,2).astype('float64')
                else:
                    sf.write(p,x,sr,subtype='PCM_16'); y, dr = sf.read(p,dtype='float64',always_2d=True); assert dr==sr
                assert y.shape==x.shape, f'frame mismatch: {rel}'
                peak=float(np.max(np.abs(y))); assert peak<=10**(-1/20), f'peak failure: {rel}'
                seam = float(np.max(np.abs(y[0]-y[-1]))) if a['loop'] else None
                source_seam = float(np.max(np.abs(x[0]-x[-1]))) if a['loop'] else None
                if a['loop']: assert seam <= max(.025,source_seam+.015), f'seam failure: {rel}'
                err=float(np.sqrt(np.mean((x-y)**2)))
                row=dict(a, runtime_path=rel.as_posix(), runtime_encoding='Ogg Opus 96 kbps VBR' if a['channels']==2 else 'PCM_16', runtime_sha256=sha(p.read_bytes()), runtime_bytes=p.stat().st_size, source_bytes=len(raw), decoded_frames=len(y), decoded_peak_dbfs=round(20*np.log10(max(peak,1e-12)),3), decoded_seam_delta=seam, source_seam_delta=source_seam, rms_error=err, status='runtime derivative generated and objectively checked; audition and engine integration pending')
                rows.append(row)
    assert len(rows)==61 and sum(a['loop'] for a in rows)==16
    manifest={'request_id':'AUDIO-002','version':'0.3-runtime-proposal','contract_version':'0.3','source_zip_sha256':ZIP_SHA,'loop_end_convention':'exclusive decoded sample frames at 48000 Hz','path_status':'proposed; lead approval required','assets':rows}
    (root/BASE/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    report={'count':len(rows),'loops':sum(a['loop'] for a in rows),'source_bytes':sum(a['source_bytes'] for a in rows),'runtime_bytes':sum(a['runtime_bytes'] for a in rows),'max_decoded_peak_dbfs':max(a['decoded_peak_dbfs'] for a in rows),'max_loop_seam_delta':max(a['decoded_seam_delta'] for a in rows if a['loop']),'checks':'source SHA, decoded frames/channels, peak <= -1 dBFS, seam delta <= max(0.025, source+0.015); no subjective audition or engine test'}
    (root/BASE/'validation.json').write_text(json.dumps(report,indent=2)+'\n'); print(json.dumps(report))
if __name__=='__main__': build(pathlib.Path(sys.argv[1]),pathlib.Path(sys.argv[2]))
