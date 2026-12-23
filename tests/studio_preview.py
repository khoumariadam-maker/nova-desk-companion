from preview import launch, sync_playwright, root
import sys
with sync_playwright() as p:
    b=launch(p)
    page=b.new_page()
    page.on('pageerror',lambda e:print('ERROR', e.stack))
    page.on('console',lambda m: print(m.type,m.text) if m.type in ['error','warning'] else None)
    page.goto((root/'studio/index.html').as_uri())
    for arg in sys.argv[1:] or ['1440x900-play','390x844-play','1280x800-mech']:
        dim,tab=arg.split('-')
        w,h=map(int,dim.split('x'))
        page.set_viewport_size(dict(width=w,height=h))
        page.evaluate('tab=>go(tab)',tab)
        if tab=='mech':page.evaluate('twin.explode=.8;twin.yaw=-31;twin.pitch=19;build()')
        page.wait_for_timeout(1650)
        print(arg,page.evaluate('[brain.t, twin.gl?.getError(), document.body.scrollWidth]'))
        page.screenshot(path=root/'docs/v2'/(arg+'.png'),full_page=True)
    b.close()
