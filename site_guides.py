"""Build the public reading copy from the prompts embedded in Tailpiece."""
from html import escape
from pathlib import Path

root = Path(__file__).parent
page = (root/'site/index.html').read_text()
intro = page[page.index('<style>'):page.index('</style>')]
out = ['''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="icon.svg" type="image/svg+xml">
<title>Letter guides · Tailpiece</title>''',intro,'''
section{display:block;max-width:720px;padding:40px 0}
h1{font-size:48px} h2{font-size:25px;margin:0 0 8px}
p{max-width:none;margin:16px 0} li{margin-bottom:8px}
div{padding:24px 0;border-top:1px solid #bbc6d3}
</style><main><header><a href="index.html">Back to Tailpiece</a><a href="#sources">Sources</a></header></main>
<section><h1>Letter guides</h1>
<p>These are the prompts you’ll see beside your letter. Use whichever ones help. You can skip all three and still use the guide to suggest illustrations.</p>
<div id="sources">Each guide follows a passage or an example in one of three books. The wording is modern. Follow the source beneath a guide to read the book.</div>
<p>Choose an occasion to read its prompts.</p><ul>''']
guides = (root/'writer/letters.txt').read_text().splitlines()
blocks = []
for i,row in enumerate(guides,1):
    title,a,b,c,_,source = map(escape,row.split('|'))
    book = {'Carroll':38065,'Crowther':22222,'Post':14314}[source.split(',')[0]]
    out.append(f'<li><a href="#guide{i}">{title}</a></li>')
    blocks.append(f'<div id="guide{i}"><h2>{title}</h2><ol><li>{a}</li><li>{b}</li><li>{c}</li></ol><p><a href="https://www.gutenberg.org/ebooks/{book}">{source}</a></p><a href="#sources">All guides</a></div>')
out.extend(['</ul>',*blocks,'</section></html>'])
(root/'site/guides.html').write_text('\n'.join(out)+'\n')
