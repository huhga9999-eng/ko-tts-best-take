"""ko-tts-best-take: generate several CosyVoice 3 takes of a Korean line, keep the ones whose
words come out right (checked with Whisper), and pick the most expressive one.

CosyVoice 3 sounds natural and emotional in Korean but sometimes misreads words
(e.g. '아니지' -> '알지'). One take is a gamble; five takes + an automatic check is not.

  python best_take.py "아 진짜... 이건 좀 아니지." out.wav --voice myvoice [--takes 5] [--instruct "화난 말투로"]

Needs VoiceStudio (https://voicestudio.sh) with the cosyvoice engine installed and a voice cloned:
  voicestudio voices clone --name myvoice --language ko --engine cosyvoice --audio sample.wav
Tip: clone WITHOUT --ref-text. With the sample's transcript, CosyVoice copies the sample's
(usually calm) delivery and the emotion goes flat.
"""
import argparse, difflib, os, re, shutil, subprocess, sys, tempfile

VS_DEFAULT = os.path.expandvars(r'%LOCALAPPDATA%\Programs\VoiceStudio\resources\cli\voicestudio.exe')


def norm(s):
    return re.sub(r'[^가-힣a-zA-Z0-9]', '', s)


def score(want, got):
    """How close the transcript is to the script (0..1), ignoring spaces and punctuation."""
    return difflib.SequenceMatcher(None, norm(want), norm(got)).ratio()


def lively(path, text):
    """Expressiveness: pitch movement (semitones) + speaking rate (chars/s) + pitch height."""
    import librosa, numpy as np
    x, sr = librosa.load(path, sr=16000)
    f0, vo, _ = librosa.pyin(x, fmin=70, fmax=450, sr=sr, frame_length=1024)
    f0 = f0[vo & ~np.isnan(f0)]
    if not len(f0): return 0.0
    semi = float(np.std(12 * np.log2(f0 / np.median(f0))))
    rate = len(norm(text)) / max(0.3, len(x) / sr)
    return semi + 0.5 * rate + float(np.median(f0)) / 60


def pick(takes, ok_at=0.9):
    """takes = [(match, lively, path)]. Most lively among correct takes, else the best match."""
    ok = [t for t in takes if t[0] >= ok_at]
    return max(ok, key=lambda t: t[1]) if ok else max(takes)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('text'); ap.add_argument('out')
    ap.add_argument('--voice', required=True, help='VoiceStudio voice name')
    ap.add_argument('--takes', type=int, default=5)
    ap.add_argument('--instruct', default=None, help='emotion/style in words, e.g. "신난 말투로"')
    ap.add_argument('--voicestudio', default=os.environ.get('VOICESTUDIO', VS_DEFAULT), help='path to voicestudio CLI')
    a = ap.parse_args()
    from transformers import pipeline
    import torch
    asr = pipeline('automatic-speech-recognition', model='openai/whisper-small', device=0 if torch.cuda.is_available() else -1)
    tmp = tempfile.mkdtemp()
    takes = []
    for k in range(a.takes):
        p = os.path.join(tmp, f't{k}.wav')
        cmd = [a.voicestudio, 'speak', '--voice', a.voice, '--engine', 'cosyvoice', '--language', 'ko',
               '--seed', str(k + 1), '-o', p, '--overwrite', a.text]
        if a.instruct: cmd += ['--instruct', a.instruct]
        r = subprocess.run(cmd, capture_output=True, text=True, encoding='utf-8', errors='replace',
                           env={**os.environ, 'PYTHONIOENCODING': 'utf-8'})
        if r.returncode or not os.path.exists(p):
            sys.exit('VoiceStudio failed: ' + (r.stderr or r.stdout)[-300:])
        got = asr(p, generate_kwargs={'language': 'korean', 'task': 'transcribe'})['text']
        s, e = score(a.text, got), lively(p, a.text)
        print(f'  take {k + 1}: match {s:.2f} · lively {e:.1f}  "{got.strip()}"')
        takes.append((s, e, p))
    s, e, p = pick(takes)
    shutil.copy(p, a.out)
    shutil.rmtree(tmp, ignore_errors=True)
    print(f'saved: {a.out} (match {s:.2f}, lively {e:.1f})' + ('  ⚠ check by ear: no take matched well' if s < 0.85 else ''))


if __name__ == '__main__':
    assert score('아 진짜... 이건 좀 아니지.', '아 진짜 이건 좀 아니지') == 1.0 and score('아니지', '알지') < 0.85
    assert pick([(1.0, 5, 'a'), (0.95, 8, 'b'), (0.6, 20, 'c')])[2] == 'b'   # wrong take never wins on liveliness
    assert pick([(0.5, 9, 'a'), (0.7, 1, 'b')])[2] == 'b'                    # nothing correct -> closest match
    if len(sys.argv) > 1: main()
