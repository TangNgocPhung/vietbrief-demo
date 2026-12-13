"""Optional remote checkpoint bootstrap for hosted deployments (HF Spaces / Docker).

Downloads fine-tuned checkpoints from Hugging Face Hub, a shared Google Drive
folder, or direct archive URLs into a local cache directory, extracts any
archives safely, and discovers evaluated mT5/ViT5 best/ directories.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import tarfile
import threading
import urllib.request
import zipfile

ROOT = Path(__file__).resolve().parent
WEIGHT_FILES = (
    'model.safetensors',
    'model.safetensors.index.json',
    'pytorch_model.bin',
    'pytorch_model.bin.index.json',
)
TOKENIZER_FILES = ('spiece.model', 'tokenizer.json')
GDRIVE_FOLDER_RE = re.compile(r'/folders/([A-Za-z0-9_-]{10,})')
GDRIVE_ID_PARAM_RE = re.compile(r'[?&]id=([A-Za-z0-9_-]{10,})')
GDRIVE_RAW_ID_RE = re.compile(r'^[A-Za-z0-9_-]{20,}$')


def extract_gdrive_folder_id(value: str) -> str | None:
    """Extract a Google Drive folder ID from a URL (including /u/0/ links) or raw ID."""
    cleaned = value.strip()
    if not cleaned:
        return None
    for pattern in (GDRIVE_FOLDER_RE, GDRIVE_ID_PARAM_RE):
        match = pattern.search(cleaned)
        if match:
            return match.group(1)
    if GDRIVE_RAW_ID_RE.match(cleaned) and re.search(r'[A-Z0-9]', cleaned):
        return cleaned
    return None


def normalize_gdrive_folder_url(value: str) -> tuple[str, str]:
    """Return (folder_id, canonical_folder_url) for a Google Drive folder."""
    folder_id = extract_gdrive_folder_id(value)
    if not folder_id:
        raise ValueError(f'Không nhận diện được ID thư mục Google Drive từ: {value}')
    return folder_id, f'https://drive.google.com/drive/folders/{folder_id}'


def _is_within(base: Path, target: Path) -> bool:
    try:
        target.resolve().relative_to(base.resolve())
        return True
    except ValueError:
        return False


def safe_extract_zip(archive: Path, dest_dir: Path) -> int:
    """Extract a ZIP archive into dest_dir while blocking path traversal."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            member_path = Path(info.filename)
            if member_path.is_absolute() or any(part == '..' for part in member_path.parts):
                raise ValueError(f'Đường dẫn không an toàn trong tệp nén: {info.filename}')
            if '__MACOSX' in member_path.parts:
                continue
            target = dest_dir / member_path
            if not _is_within(dest_dir, target):
                raise ValueError(f'Đường dẫn vượt khỏi thư mục đích: {info.filename}')
            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(info, 'r') as src, open(target, 'wb') as dst:
                    while chunk := src.read(1024 * 1024):
                        dst.write(chunk)
                extracted += 1
    return extracted


def safe_extract_tar(archive: Path, dest_dir: Path) -> int:
    """Extract a tar/tar.gz archive into dest_dir while blocking traversal and links."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    extracted = 0
    with tarfile.open(archive, 'r:*') as tf:
        for member in tf.getmembers():
            member_path = Path(member.name)
            if member_path.is_absolute() or any(part == '..' for part in member_path.parts):
                raise ValueError(f'Đường dẫn không an toàn trong tệp nén: {member.name}')
            if member.issym() or member.islnk():
                continue
            target = dest_dir / member_path
            if not _is_within(dest_dir, target):
                raise ValueError(f'Đường dẫn vượt khỏi thư mục đích: {member.name}')
            if member.isdir():
                target.mkdir(parents=True, exist_ok=True)
            elif member.isfile():
                target.parent.mkdir(parents=True, exist_ok=True)
                src = tf.extractfile(member)
                if src is not None:
                    with src, open(target, 'wb') as dst:
                        while chunk := src.read(1024 * 1024):
                            dst.write(chunk)
                    extracted += 1
    return extracted


def _zip_has_flat_model_files(archive: Path) -> bool:
    """Detect flat ZIPs containing config.json at archive root."""
    with zipfile.ZipFile(archive) as zf:
        for info in zf.infolist():
            parts = [p for p in Path(info.filename).parts if p not in ('', '.')]
            if len(parts) == 1 and parts[0] == 'config.json':
                return True
    return False


def extract_archives(root_dir: Path, remove_after: bool = False) -> int:
    """Extract all .zip and .tar.gz/.tgz archives under root_dir (up to 2 passes)."""
    total_archives = 0
    processed: set[Path] = set()
    for _ in range(2):
        archives = sorted(
            path for path in root_dir.rglob('*')
            if path.is_file() and path not in processed and (
                path.suffix.lower() == '.zip'
                or path.name.lower().endswith(('.tar.gz', '.tgz'))
            )
        )
        if not archives:
            break
        for archive in archives:
            processed.add(archive)
            if archive.suffix.lower() == '.zip':
                target_dir = (root_dir / archive.stem) if _zip_has_flat_model_files(archive) else root_dir
                safe_extract_zip(archive, target_dir)
            else:
                safe_extract_tar(archive, root_dir)
            total_archives += 1
            if remove_after:
                archive.unlink(missing_ok=True)
    return total_archives


def _classify_checkpoint(checkpoint_dir: Path, search_root: Path) -> str | None:
    rel_parts = [part.lower() for part in checkpoint_dir.relative_to(search_root).parts]
    model_type = ''
    name_or_path = ''
    try:
        cfg = json.loads((checkpoint_dir / 'config.json').read_text(encoding='utf-8-sig'))
        if isinstance(cfg, dict):
            model_type = str(cfg.get('model_type', '')).lower()
            name_or_path = str(cfg.get('_name_or_path', '')).lower()
    except (ValueError, OSError):
        pass

    if 'mt5' in model_type or 'mt5' in name_or_path or any('mt5' in part for part in rel_parts):
        return 'mt5'
    if 'vit5' in name_or_path or any('vit5' in part for part in rel_parts):
        return 'vit5'
    if model_type == 't5':
        return 'vit5'
    return None


def discover_checkpoints(search_root: Path) -> dict[str, Path]:
    """Find mT5 and ViT5 checkpoint directories under search_root.

    Prefers evaluated checkpoints (with test_info.json beside best/), directories
    named best/, and newer run names (e.g. run04 over run01).
    """
    if not search_root.is_dir():
        return {}
    candidates: dict[str, list[tuple[bool, bool, str, Path]]] = {'mt5': [], 'vit5': []}
    for config_file in sorted(search_root.rglob('config.json')):
        directory = config_file.parent
        has_weights = any((directory / name).is_file() for name in WEIGHT_FILES)
        has_tokenizer = any((directory / name).is_file() for name in TOKENIZER_FILES)
        if not (has_weights and has_tokenizer):
            continue
        key = _classify_checkpoint(directory, search_root)
        if key not in candidates:
            continue
        has_test_info = (directory.parent / 'test_info.json').is_file()
        is_best = directory.name.lower() == 'best'
        candidates[key].append((has_test_info, is_best, str(directory), directory))

    discovered: dict[str, Path] = {}
    for key, items in candidates.items():
        if items:
            items.sort(key=lambda item: (item[0], item[1], item[2]), reverse=True)
            discovered[key] = items[0][3]
    return discovered


def _source_signature(env: dict[str, str]) -> str:
    payload = {
        'HF_MODEL_REPO': env.get('HF_MODEL_REPO', '').strip(),
        'HF_MODEL_REVISION': env.get('HF_MODEL_REVISION', '').strip(),
        'GDRIVE_FOLDER_URL': env.get('GDRIVE_FOLDER_URL', '').strip(),
        'CHECKPOINT_URLS': env.get('CHECKPOINT_URLS', '').strip(),
    }
    raw = json.dumps(payload, sort_keys=True).encode('utf-8')
    return hashlib.sha256(raw).hexdigest()[:16]


class ModelBootstrap:
    """Manages optional background download and discovery of remote checkpoints."""

    def __init__(self, service, cache_dir: Path | None = None):
        self.service = service
        default_cache = Path(os.environ.get('CHECKPOINT_CACHE_DIR', '') or (ROOT / '.runtime' / 'checkpoints'))
        self.cache_dir = (cache_dir or default_cache).expanduser()
        self._lock = threading.Lock()
        self._thread: threading.Thread | None = None
        self._state = {
            'state': 'idle',
            'preparing': False,
            'source': None,
            'message': '',
            'found': [],
        }

    def configured_sources(self) -> list[tuple[str, str]]:
        sources: list[tuple[str, str]] = []
        hf_repo = os.environ.get('HF_MODEL_REPO', '').strip()
        gdrive = os.environ.get('GDRIVE_FOLDER_URL', '').strip()
        urls = os.environ.get('CHECKPOINT_URLS', '').strip()
        if hf_repo:
            sources.append(('hf_hub', hf_repo))
        if gdrive:
            sources.append(('gdrive', gdrive))
        if urls:
            sources.append(('urls', urls))
        return sources

    def snapshot(self) -> dict:
        with self._lock:
            return dict(self._state)

    def _update(self, **kwargs):
        with self._lock:
            self._state.update(kwargs)

    def _needs_bootstrap(self) -> bool:
        if not self.configured_sources():
            return False
        # Skip remote bootstrap if both models are already configured and valid locally.
        return not all(self.service.model_status(key)['available'] for key in ('mt5', 'vit5'))

    def start(self) -> bool:
        if not self._needs_bootstrap():
            return False
        sources = self.configured_sources()
        source_label = '+'.join(kind for kind, _ in sources)
        signature = _source_signature(dict(os.environ))
        marker = self.cache_dir / '.bootstrap_complete.json'
        if marker.is_file():
            try:
                saved = json.loads(marker.read_text(encoding='utf-8'))
                if saved.get('signature') == signature:
                    found = discover_checkpoints(self.cache_dir)
                    if found:
                        self.service.set_discovered_paths(found)
                        self._update(
                            state='ready',
                            preparing=False,
                            source=source_label,
                            message='Checkpoint đã sẵn sàng trong bộ nhớ đệm.',
                            found=sorted(found.keys()),
                        )
                        return False
            except (ValueError, OSError):
                pass

        self._update(
            state='downloading',
            preparing=True,
            source=source_label,
            message='Đang tải checkpoint mT5 & ViT5 về máy chủ…',
            found=[],
        )
        self._thread = threading.Thread(
            target=self._run,
            args=(sources, source_label, signature, marker),
            daemon=True,
            name='vietbrief-model-bootstrap',
        )
        self._thread.start()
        return True

    def _download_hf_repo(self, repo_id: str, dest: Path):
        from huggingface_hub import snapshot_download

        token = os.environ.get('HF_TOKEN', '').strip() or None
        revision = os.environ.get('HF_MODEL_REVISION', '').strip() or None
        snapshot_download(
            repo_id=repo_id,
            revision=revision,
            local_dir=str(dest),
            token=token,
            local_files_only=False,
        )

    def _download_gdrive_folders(self, raw_value: str, dest: Path):
        import gdown

        items = [part.strip() for part in raw_value.split(',') if part.strip()]
        for index, item in enumerate(items):
            folder_id, canonical_url = normalize_gdrive_folder_url(item)
            target = dest if len(items) == 1 else dest / f'gdrive_{index}_{folder_id[:8]}'
            target.mkdir(parents=True, exist_ok=True)
            files = gdown.download_folder(
                url=canonical_url,
                output=str(target),
                quiet=False,
                use_cookies=False,
                remaining_ok=True,
            )
            if not files:
                raise RuntimeError(
                    'Không tải được tệp nào từ Google Drive. '
                    'Hãy kiểm tra thư mục đã bật chia sẻ "Bất kỳ ai có đường liên kết" (Người xem) chưa.'
                )

    def _download_urls(self, raw_value: str, dest: Path):
        from urllib.parse import urlsplit

        items = [part.strip() for part in raw_value.split(',') if part.strip()]
        dest.mkdir(parents=True, exist_ok=True)
        for index, url in enumerate(items):
            parsed = urlsplit(url)
            if parsed.scheme not in ('http', 'https'):
                raise ValueError(f'Chỉ hỗ trợ đường dẫn http/https cho checkpoint: {url}')
            if 'drive.google.com' in (parsed.hostname or '').lower():
                import gdown
                out = gdown.download(url=url, output=str(dest) + os.sep, quiet=False, fuzzy=True)
                if not out:
                    raise RuntimeError(f'Không tải được tệp Google Drive: {url}')
            else:
                raw_name = Path(parsed.path).name
                filename = re.sub(r'[^A-Za-z0-9._-]', '_', raw_name) if raw_name not in ('', '.', '..') else ''
                filename = filename or f'checkpoint_{index}.zip'
                urllib.request.urlretrieve(url, dest / filename)

    def _run(self, sources: list[tuple[str, str]], source_label: str, signature: str, marker: Path):
        try:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
            for kind, value in sources:
                if kind == 'hf_hub':
                    self._update(message=f'Đang tải checkpoint từ Hugging Face Hub ({value})…')
                    self._download_hf_repo(value, self.cache_dir)
                elif kind == 'gdrive':
                    self._update(message='Đang tải checkpoint từ Google Drive…')
                    self._download_gdrive_folders(value, self.cache_dir)
                elif kind == 'urls':
                    self._update(message='Đang tải gói checkpoint từ đường dẫn cấu hình…')
                    self._download_urls(value, self.cache_dir)

            self._update(state='extracting', message='Đang giải nén và kiểm tra checkpoint…')
            extract_archives(self.cache_dir, remove_after=True)
            found = discover_checkpoints(self.cache_dir)
            if not found:
                raise RuntimeError(
                    'Đã tải xong nhưng không tìm thấy thư mục checkpoint hợp lệ '
                    '(cần config.json, trọng số model.safetensors/pytorch_model.bin và tokenizer).'
                )
            self.service.set_discovered_paths(found)
            marker.write_text(
                json.dumps({'signature': signature, 'found': {k: str(v) for k, v in found.items()}}, indent=2),
                encoding='utf-8',
            )
            self._update(
                state='ready',
                preparing=False,
                source=source_label,
                message='Checkpoint đã sẵn sàng.',
                found=sorted(found.keys()),
            )
            print(f'[VietBrief] Bootstrap ready: {", ".join(f"{k}={v}" for k, v in found.items())}', flush=True)
        except Exception as exc:
            error_msg = f'Không tải được checkpoint ({type(exc).__name__}): {str(exc)[:260]}'
            print(f'[VietBrief] Bootstrap error: {error_msg}', flush=True)
            self._update(
                state='error',
                preparing=False,
                source=source_label,
                message=error_msg,
            )
