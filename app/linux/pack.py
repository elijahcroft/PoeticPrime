"""Builds app/primesearch-linux.tar.gz, the ready-to-run Linux copy of the search.

It contains PRST, which has no stated license, so the package is for our own PCs and stays out of Git.
"""
import gzip
import io
import pathlib
import tarfile

APP = pathlib.Path(__file__).resolve().parent.parent
TOP = 'primesearch'
FILES = {'start.sh': 'linux/start.sh', 'watch.sh': 'linux/watch.sh', 'README.txt': 'linux/README.txt',
         'search/primesearch.py': 'linux/primesearch.py', 'search/job.txt': 'search/job.txt',
         'search/candidates.txt': 'search/candidates.txt', 'search/known.txt': '../benchmark/known-prime-and-composite.txt',
         'viewer/viewer.py': 'viewer/viewer.py', 'viewer/index.html': 'viewer/index.html', 'viewer/verses.json': 'viewer/verses.json'}

with tarfile.open(APP / 'primesearch-linux.tar.gz', 'w:gz') as tar:
    def add(name, data, run):
        info = tarfile.TarInfo(f'{TOP}/{name}')
        info.size, info.mode, info.mtime = len(data), 0o755 if run else 0o644, 1797973200
        tar.addfile(info, io.BytesIO(data))
    for name, source in FILES.items():
        add(name, (APP / source).read_bytes().replace(b'\r\n', b'\n'), name.endswith(('.sh', 'primesearch.py')))
    add('search/prst', gzip.decompress((APP / '../benchmark/prst-linux.gz').read_bytes()), True)
print('Wrote', APP / 'primesearch-linux.tar.gz')
