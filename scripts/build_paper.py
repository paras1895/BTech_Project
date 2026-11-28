"""Create an editable LaTeX working draft from paper/draft.md; no submission claim.

Run xelatex + bibtex separately if installed. Does not invent author metadata.
"""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'paper/draft.md').read_text().splitlines()
def escape(s):
    s=s.replace('**','').replace('`','')
    return ''.join({'\\':r'\textbackslash{}','&':r'\&','%':r'\%','$':r'\$','#':r'\#','_':r'\_','{':r'\{','}':r'\}','~':r'\textasciitilde{}','^':r'\textasciicircum{}'}.get(c,c) for c in s)
lines=[r'\documentclass[10pt,twocolumn]{article}',r'\usepackage[margin=0.75in]{geometry}',r'\usepackage{fontspec,graphicx,booktabs,hyperref}',r'\setmainfont{Latin Modern Roman}',r'\title{'+escape(source[0][2:])+r'}',r'\author{Author metadata pending verification}',r'\date{Working draft: contract benchmark and local application}',r'\begin{document}',r'\maketitle']
i=1
while i<len(source):
    line=source[i]
    if line.startswith('## '):
        heading=re.sub(r'^\d+[A-Z]?\s+','',line[3:]);lines.append(r'\section{'+escape(heading)+'}')
    elif line.startswith('|'):
        table=[]
        while i<len(source) and source[i].startswith('|'):
            cells=[c.strip() for c in source[i].strip('|').split('|')]
            if not all(re.fullmatch('[-:]+',c) for c in cells):table.append(cells)
            i+=1
        cols=len(table[0]);lines.extend([r'\begin{table*}[t]',r'\centering\small',r'\caption{Measured publisher-label contract results; validation-selected alert thresholds.}',r'\begin{tabular}{l'+('r'*(cols-1))+'}',r'\toprule'])
        for n,row in enumerate(table):
            lines.append(' & '.join(escape(v) for v in row)+r' \\')
            if n==0:lines.append(r'\midrule')
        lines.extend([r'\bottomrule',r'\end{tabular}',r'\end{table*}']);continue
    else:lines.append(escape(line))
    i+=1
lines.extend([r'\nocite{P01,P02,P03,P04,P05}',r'\bibliographystyle{plain}',r'\bibliography{references}',r'\end{document}'])
(ROOT/'paper/paper.tex').write_text('\n'.join(lines)+'\n')
print('Updated paper/paper.tex from the working Markdown draft. TeX compilation is a separate check.')
