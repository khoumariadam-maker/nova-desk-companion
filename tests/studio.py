"""NOVA V2 offline integration. Never choose a real port or request media."""
from preview import root, launch,sync_playwright
from pathlib import Path
import sys,json
with sync_playwright() as p:
    browser=launch(p)
    page=browser.new_page(viewport={'width':1200,'height':800},accept_downloads=True)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e.stack)))
    page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    page.on('requestfailed',lambda r:errors.append(r.url))
    page.on('request',lambda r:errors.append(r.url) if r.url.startswith('http') else None)
    page.set_default_timeout(12000)
    page.goto((root/'studio/index.html').as_uri())
    def js(code):
        return page.evaluate(code)
    def check(code):
        assert js(code),code
    def click(sel):
        page.locator(sel).first.click()
    page.wait_for_function("brain.t>1.2")
    check("!!twin.gl && twin.gl.getError()===0 && !cameraStream && !soundStream && !link.active")
    print('Chromium',browser.version,'WebGL 2 boot, private inputs off')
    print('poses',js("""()=>{
      const c=document.createElement('canvas');c.width=128;c.height=64;
      const a=poses.map(p=>[p,paintFace(c,p,1,neutral,[0,0],1,false).join(',')])
      return [a.filter(v=>!/[1-9]/.test(v[1])).map(v=>v[0]),new Set(a.map(v=>v[1])).size]
    }"""))
    check("new Set(poses.map(p=>paintFace(pixel,p,1,neutral,[0,0],1,false).join(','))).size===26")
    click('#act0')
    check("mem.data.count===1")
    click('#nav-brain')
    click('#stroke')
    check("mem.data.count===2")
    js("mem.save()")
    page.reload()
    check("mem.data.count===2")
    js("go('play');interact('Arrive');brain.s.target=.8; for(let n=0;n<24;n++)advance()")
    check('joint.pos[0]>0 && brain.gaze[0]>.7')
    print('Interaction, memory reload, attention')
    for width,height in [(1440,900),(1280,720),(390,844),(360,800)]:
        page.set_viewport_size(dict(width=width,height=height))
        overflow=js("""()=>pages.map(([id])=>{
           go(id);const p=document.querySelector('#panel')
           return [id,document.documentElement.scrollWidth-innerWidth,p.scrollWidth-p.clientWidth]
        }).filter(r=>r[1]>1||r[2]>2)""")
        print('Overflow',width,overflow)
        assert not overflow
    page.set_viewport_size(dict(width=1200,height=800))
    js("go('face')")
    click('[data-pose="21"]')
    page.locator('#fleft').fill('30')
    click('#savePose')
    click('#clip')
    check("clip>0&&timeline[0].opt.left===30")
    for lab,button,name in [('face','exportFace','nova_oled'),('motion','exportMove','nova_motion'),('audio','exportSound','nova_score'),('ai','dataset','nova-window')]:
        js("go('"+lab+"')")
        if lab=='audio':
            click('#addNote');click('#listen')
            check("!!audioContext")
        if lab=='motion':
            click('#move');click('#stop')
            check('joint.stop')
            click('#stop')
        if lab=='ai':
            page.select_option('#gesture','shaken')
            check("document.querySelector('#prediction').textContent.includes('shaken')")
        with page.expect_download() as wait:
            click('#'+button)
        out=wait.value
        assert name in out.suggested_filename
        text=out.path().read_text()
        if lab=='ai':
            assert json.loads(text)['source']=='synthetic'
        else:
            assert name in text
            (root/'firmware/.pio'/out.suggested_filename).write_text(text)
        print(lab,out.suggested_filename,len(text))
    js("go('sensors')")
    click('#record')
    page.wait_for_function("recorded.length>=4")
    click('#record');click('#replay')
    page.wait_for_function("mode==='Recorded'&&stream!==null")
    click('#replay')
    check("live()")
    js("go('device')")
    click('#mock')
    page.wait_for_function("mode==='Mock'&&stream?.mock")
    page.select_option('#hz','50');click('#sendRate');click('#sendFace')
    page.wait_for_function("stream.face==='HAPPY'")
    page.wait_for_function('sensorHistory.length>40')
    js("go('ai')")
    with page.expect_download() as wait:
        click('#dataset')
    assert json.loads(wait.value.path().read_text())['source']=='mock'
    js("go('device')")
    click('#unlink')
    check("live()&&!stream&&!sensorHistory.some(a=>a.mock)")
    print('Capture, replay, mock handshake, 50 Hz capture, face command and source separation')
    js("go('debug');faults.forEach((k,i)=>document.getElementById('fault'+i).click());advance()")
    check("brain.blind&&joint.stop&&brain.face==='Low battery'")
    click('#corrupt');click('#restore')
    check("brain.events.some(e=>e.reason.includes('Recovered backup'))&&brain.faults.size===0")
    click('#stop')
    js("go('power')")
    click('#charge')
    check("power(brain).mode==='Charging'")
    js("go('mech')")
    click('#xray')
    page.locator('#explode').fill('65')
    check('twin.xray&&twin.explode===.65')
    page.select_option('#part','U1');click('#cross')
    check("tab==='pcb'&&BOARD.parts.length===64")
    page.select_option('#net','PAN');click('#flip')
    js("go('schematic')")
    check("document.querySelector('#schematic img').naturalWidth>0")
    page.select_option('#inspect','J4');click('#locate')
    check("selected==='J4'&&tab==='pcb'")
    js("go('bom')")
    page.select_option('#tier','Pro')
    check("document.querySelector('#total').textContent.includes('24,100')")
    page.locator('#find').fill('BME280');click('#bom .link')
    check("tab==='pcb'&&selected==='U5'")
    print('Fault recovery, power, exploded X-ray, Rev B cross-probes, costing')
    print('Errors',errors[:4])
    assert not errors
    browser.close()
