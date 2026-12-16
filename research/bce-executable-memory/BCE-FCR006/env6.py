import sys
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'BCE-FCR005'))
from common import check, sha, dump, worker
ARMS = ('rank','compose','exact','canonical','recursive')
