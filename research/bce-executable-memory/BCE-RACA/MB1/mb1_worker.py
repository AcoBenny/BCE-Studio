"""Dedicated child for the original COG005 interactive entry. No extra solver."""
import argparse
import builtins
import json
from pathlib import Path
import sys
from unittest.mock import patch


def ask(question=''):
    print('BCE_PROMPT '+json.dumps(question,ensure_ascii=True),flush=True)
    line=sys.stdin.readline(24577)
    if not line or len(line)>24576:
        raise EOFError('Response unavailable')
    value=json.loads(line)
    if type(value) is not str or len(value.encode('utf-8'))>4096 or any(c in value for c in '\r\n\x00'):
        raise ValueError('Response rejected')
    return value


def main():
    p=argparse.ArgumentParser();p.add_argument('--cog',type=Path,required=True);p.add_argument('--engine',type=Path,required=True);p.add_argument('--work',type=Path,required=True);a=p.parse_args()
    sys.path.insert(0,str(a.cog.resolve()))
    import cog005_product as product
    with patch.object(builtins,'input',ask), patch.object(sys,'argv',[str(a.cog/'cog005_product.py'),'--engine',str(a.engine),'--work',str(a.work)]):
        return product.main()


if __name__=='__main__':raise SystemExit(main())
