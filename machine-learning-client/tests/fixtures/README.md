# Filler Word Coach audio fixtures

Look up each clip in [expected.json](expected.json) by filename without its
extension. Its entry gives the reference script, filler counts, and long-pause count.

The WAV files are from *DisfluencySpeech* by Kyra Wang and Dorien
Herremans. The [Apache 2.0 license](LICENSE.txt) covers those WAV files.
The M4A files are team recordings.

- [no-fillers.wav](https://huggingface.co/datasets/amaai-lab/DisfluencySpeech/viewer/default/train?row=1)
- [two-uh.wav](https://huggingface.co/datasets/amaai-lab/DisfluencySpeech/viewer/default/train?row=11)
- [two-um.wav](https://huggingface.co/datasets/amaai-lab/DisfluencySpeech/viewer/default/train?row=66)
- [inserted-long-pause.wav](https://huggingface.co/datasets/amaai-lab/DisfluencySpeech/viewer/default/train?row=28)

The long-pause clip was edited to insert 2 seconds of silence into a sentence
break at 3.38 seconds. The resulting gap is about 2.5 seconds.

[DisfluencySpeech paper](https://arxiv.org/abs/2406.08820)
