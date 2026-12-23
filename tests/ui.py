"""End-to-end smoke tests. Uses an offline file URL and an existing Chromium."""
from preview import root,launch,sync_playwright
with sync_playwright() as p:
    browser=launch(p)
    page=browser.new_page(viewport={'width':1366,'height':768})
    page.set_default_timeout(8500)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('requestfailed',lambda r:errors.append(r.url))
    page.goto((root/'simulator/index.html').as_uri())
    click=page.click
    def state(k):
        try:page.wait_for_function('k=>robot.state===k',arg=k)
        except Exception:
            print('Waiting for',k,page.evaluate('({robot:robot.state,history:logs[0].slice(0,8),fps:document.querySelector("#fps").textContent})'),errors)
            raise
    state('IDLE')
    for key in page.evaluate('Object.keys(CONFIG.emotions)'):
        click(f'[data-mood="{key}"]')
        state(key)
    print('10 expression controls')
    click('#reset')
    click('#tap');state('HAPPY')
    page.wait_for_function('!robot.pressed && !robot.raw')
    click('#reset')
    page.evaluate("""async()=>{
      for(let i=0;i<3;i++){
        document.querySelector('#tap').click()
        await new Promise(done=>setTimeout(done,220))
      }
    }""")
    state('ANGRY')
    page.wait_for_function('!robot.pressed && !robot.raw')
    click('#hold');state('SLEEPING')
    page.wait_for_function('!robot.pressed && !robot.raw')
    click('#pad');state('HAPPY')
    click('#reset');click('#shake');state('DIZZY')
    for k in ('L','R'):
        click('#reset');click('#tilt'+k);state('CURIOUS')
    click('#reset')
    page.locator('#temp').fill('40');state('SAD')
    click('#fault');state('IDLE')
    click('#fault');state('SAD')
    click('#reset')
    page.locator('#rh').fill('5');state('SAD')
    click('#auto')
    assert page.evaluate('!robot.auto')
    click('#boot');assert page.evaluate('robot.boot')
    click('#rst');state('IDLE')
    click('#sound');assert page.evaluate('audible');click('#sound')
    click('#serial');click('#clear');click('#events')
    click('#grid');click('#expand');page.keyboard.press('Escape')
    print('Touch, hold, rapid taps, wake, tilt, shake, fault, environment, sound toggle, boot, reset, logs, viewport')
    def tab(name):click(f'nav [data-page="{name}"]')
    tab('pcb')
    page.fill('#ref','U4')
    page.wait_for_function("selected==='U4'")
    page.select_option('#net',label='SDA')
    click('#layer2');click('#layer2');click('#flip')
    click('#pcb .zoom button:last-child')
    assert '1.25' in page.locator('#pcb .art').get_attribute('style')
    click('#cad')
    for i in range(7):
        page.select_option('dialog select',index=i)
        page.wait_for_function('()=>{const image=document.querySelector("dialog img");return image.complete && image.naturalWidth>0}')
    click('dialog .bar button')
    print('Loaded all seven native and mechanical views')
    tab('sensors');click('#bump');state('SURPRISED')
    tab('states');click('[data-state="ANGRY"] button');state('ANGRY')
    tab('bom');page.fill('#find','BME280')
    assert page.locator('#bom tbody tr').count()==1
    assert page.locator('#states tbody tr').count()==10
    click('#bom td button')
    page.wait_for_function("selected==='U5'")
    tab('schematic')
    assert page.eval_on_selector('#schematic img','el=>el.complete && el.naturalWidth>0')
    print('Board, sensors, state table, BOM cross-probe, schematic image')
    for w,h in [(1440,900),(1280,720),(390,844),(360,800)]:
        page.set_viewport_size({'width':w,'height':h})
        for name in ['pcb','states','sensors','bom','schematic','home']:
            tab(name)
            assert page.evaluate('document.documentElement.scrollWidth<=innerWidth'),(w,name)
    print('No horizontal page overflow in 24 layout checks')
    assert not errors,errors
    print('No JavaScript or resource failures')
    browser.close()
