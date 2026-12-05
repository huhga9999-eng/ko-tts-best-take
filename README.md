# ko-tts-best-take

Natural, emotional Korean TTS without the mispronunciations.

[CosyVoice 3](https://github.com/FunAudioLLM/CosyVoice) sounds human in Korean, but now and then it reads a word wrong
(`아니지` → `알지`). This script makes several takes of a line, transcribes each with Whisper,
throws away takes whose words don't match the script, and keeps the most expressive of the rest
(pitch movement + speaking rate). If nothing matches, it keeps the closest take and warns you.

```
take 1: match 1.00 · lively 6.4  "아 진짜 이건 좀 아니지"
take 2: match 1.00 · lively 8.6  "아 진짜 이건 좀 아니지"
take 3: match 0.95 · lively 7.5  "아.. 아 진짜 이건 좀 아니지.."
saved: out.wav (match 1.00, lively 8.6)
```

## Setup
1. Install [VoiceStudio](https://voicestudio.sh) and its `cosyvoice` engine (Windows; NVIDIA GPU recommended).
2. Clone a voice you have permission to use — **without `--ref-text`** (with it, CosyVoice copies the sample's calm delivery and the emotion goes flat):
   `voicestudio voices clone --name myvoice --language ko --engine cosyvoice --audio sample.wav`
3. `pip install -r requirements.txt`

## Use
```
python best_take.py "아파 아파 아파! 근데 색깔 왜 바뀌어?" out.wav --voice myvoice
python best_take.py "대사" out.wav --voice myvoice --takes 8 --instruct "신난 말투로"
```
`--voicestudio PATH` (or env `VOICESTUDIO`) if the CLI isn't in the default install location.
Run `python best_take.py` with no arguments to run the built-in self-check.

## Limits
- "Lively" is a heuristic; it usually agrees with the ear but not always.
- Very new slang (e.g. `줴줴`) may never come out right — respell it as it sounds.
- Only clone voices you own or have permission to use.

## 한국어 요약
CosyVoice 3로 같은 대사를 여러 번 만들고, Whisper 받아쓰기로 발음이 맞는 것만 남긴 뒤 그중 감정이 가장 큰 것을 고릅니다.
목소리 등록은 `--ref-text` 없이 하세요(넣으면 샘플의 차분한 말투를 따라 해 감정이 죽습니다).

## License
MIT. Models used: CosyVoice 3 (Apache-2.0), Whisper (MIT).
