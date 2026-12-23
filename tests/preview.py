from pathlib import Path
from playwright.sync_api import sync_playwright
import sys
root=Path(__file__).resolve().parents[1]
def launch(p):
    cached=sorted((Path.home()/'AppData/Local/ms-playwright').rglob('chrome-headless-shell.exe'))
    return p.chromium.launch(**({'executable_path':cached[-1]} if cached else {}))
if __name__=='__main__':
    with sync_playwright() as p:
        b=launch(p)
        page=b.new_page()
        page.on('pageerror',lambda e:print(e))
        page.on('console',lambda m:print(m.text) if m.type=='error' else None)
        page.goto((root/'simulator/index.html').as_uri())
        for dim in sys.argv[1:] or ['1440x900','390x844']:
            wh,_,tab=dim.partition('-')
            w,h=map(int,wh.split('x'))
            page.set_viewport_size({'width':w,'height':h})
            page.evaluate('id=>show(id)',tab or 'home')
            page.wait_for_timeout(950)
            page.screenshot(path=root/'docs'/(dim+'.png'),full_page=True)
        b.close()
