"""Run the real mT5 and ViT5 checkpoints on every library sample and save the
outputs to dist/model-examples.js, so the demo can show precomputed examples
even where no Python backend is available (e.g. GitHub Pages).

Usage (from the project folder, with models.json configured):
    .venv\\Scripts\\python.exe scripts\\generate_model_examples.py
"""
from datetime import datetime, timezone
from pathlib import Path
import json
import re
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from inference import ModelService  # noqa: E402


def load_samples() -> list[dict]:
    source = (ROOT / 'dist' / 'samples.js').read_text(encoding='utf-8')
    match = re.search(r'export const samples = (\[.*\]);', source, re.S)
    if not match:
        raise SystemExit('Không đọc được dist/samples.js')
    return json.loads(match.group(1))


def main() -> None:
    service = ModelService()
    samples = load_samples()
    examples: dict[str, dict] = {}
    # Run model by model so each checkpoint is loaded only once.
    for key in ('mt5', 'vit5'):
        status = service.model_status(key)
        if not status['available']:
            raise SystemExit(f'{key}: {status["reason"]}')
        for sample in samples:
            result = service.summarize(sample['text'], key)
            # Load time only applies to the first article; keep the other warnings.
            result['warnings'] = [w for w in result['warnings'] if not w.startswith('Nạp checkpoint')]
            result.pop('load_seconds', None)
            result['seconds'] = round(result['seconds'], 3)
            examples.setdefault(sample['key'], {})[key] = result
            print(f'{key:5} {sample["key"]:16} {result["seconds"]:6.2f}s  {result["summary"]}', flush=True)
        service.clear_cache()

    payload = {
        'generatedAt': datetime.now(timezone.utc).isoformat(timespec='seconds'),
        'checkpoint': 'run04 / best',
        'examples': examples,
    }
    out = ROOT / 'dist' / 'model-examples.js'
    out.write_text(
        '// Precomputed outputs of the fine-tuned mT5-small and ViT5-base checkpoints (run04/best)\n'
        '// on the six library samples. Regenerate with scripts/generate_model_examples.py.\n'
        f'export const modelExamples = {json.dumps(payload, ensure_ascii=False, indent=2)};\n',
        encoding='utf-8')
    print(f'Đã ghi {out}')


if __name__ == '__main__':
    main()
