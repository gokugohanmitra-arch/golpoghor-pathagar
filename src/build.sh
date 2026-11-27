#!/bin/bash
# merge base tex + batches -> master tex, then site
set -e
cd /home/claude
python3 - <<'PY'
import glob,re
base=open('cmp/new.tex',encoding='utf-8').read()
base=base[:base.rindex('\\end{document}')].rstrip()+'\n'
key=lambda f:int(re.search(r'ch(\d+)',f).group(1))
parts=[open(f,encoding='utf-8').read() for f in sorted(glob.glob('batches/ch*.tex'),key=key)]
open('devi_puranam_master.tex','w',encoding='utf-8').write(base+''.join(parts)+'\n\\end{document}\n')
PY
rm -rf site && python3 tools/tex2site.py devi_puranam_master.tex site
