# Som e avisos do descanso: folha de opções, bipes, modo silencioso e notificação no fim do descanso.
import asyncio, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ambiente import *
from playwright.async_api import async_playwright
from fake_supabase import Fake, BASE

MOCK = """
(()=>{ const sub = { endpoint:'https://push.exemplo/1', options:{}, toJSON(){ return { endpoint:this.endpoint, keys:{ p256dh:'a', auth:'b' } }; }, unsubscribe: async()=>true };
  if(window.PushManager) PushManager.prototype.getSubscription = async function(){ return sub; };
  try{ Object.defineProperty(Notification, 'permission', { get: ()=>'granted' }); }catch(e){}
  window.__tons = 0;
  const C = window.AudioContext || window.webkitAudioContext;
  if(C){ const o = C.prototype.createOscillator; C.prototype.createOscillator = function(){ window.__tons++; return o.call(this); }; }
})();
"""

async def main():
    fake = Fake(); erros = []
    async with async_playwright() as p:
        b = await p.chromium.launch(**LANCAR, ignore_default_args=['--mute-audio'])
        ctx = await b.new_context(viewport={'width':390,'height':844})
        await ctx.grant_permissions(['notifications'], origin=APP.rstrip('/'))
        await ctx.add_init_script(MOCK)
        await ctx.route(BASE + '/**', fake.handle)
        await ctx.route('https://fonts.googleapis.com/**', lambda r: r.abort())
        pg = await ctx.new_page()
        pg.on('pageerror', lambda e: erros.append(str(e)))
        await pg.goto(APP); await pg.wait_for_selector('#f-auth')
        await pg.click('[data-a=auth-tab][data-t=criar]')
        await pg.fill('#a-nome','Silas Silva'); await pg.fill('#a-email','s@s.com'); await pg.fill('#a-senha','segredo123')
        await pg.click('#f-auth button[type=submit]'); await pg.wait_for_selector('.choices')
        await pg.click('[data-a=ob-modelo]'); await pg.wait_for_selector('#f-nome'); await pg.click('[data-a=f-save]'); await pg.wait_for_selector('.wcard')
        await pg.reload(); await pg.wait_for_selector('.hero')
        await pg.click('[data-a=start]'); await pg.wait_for_selector('#set-0-0')

        # 1) a série feita começa o descanso, agenda a notificação e os bipes
        await pg.click('#set-0-0 .chk'); await pg.wait_for_selector('#rest:not([hidden])')
        print('diag:', await pg.evaluate("(async()=>({perm: Notification.permission, pm: 'PushManager' in window, reg: !!(await navigator.serviceWorker.getRegistration())}))()"))
        for _ in range(120):
            if any(c['tipo']=='notificar:descanso' for c in fake.fn_calls): break
            await asyncio.sleep(0.1)
        av = [c for c in fake.fn_calls if c['tipo']=='notificar:descanso']
        print('aviso:', av[-1]['body'] if av else None)
        assert av and av[-1]['body'].get('fim', 0) > time.time()*1000 and av[-1]['body'].get('texto','').startswith('Próxima'), av
        tons = await pg.evaluate('window.__tons'); print('tons agendados:', tons); assert tons >= 6, tons

        # 2) pular o descanso cancela a notificação
        await pg.click('[data-a=rest-skip]')
        await pg.wait_for_function("()=>document.querySelector('#rest').hidden")
        for _ in range(30):
            if any(c['tipo']=='notificar:descanso' and c['body'].get('cancelar') for c in fake.fn_calls): break
            await asyncio.sleep(0.1)
        assert any(c['body'].get('cancelar') for c in fake.fn_calls if c['tipo']=='notificar:descanso'), 'não cancelou'

        # 3) folha de som: opções, teste e desligar os bipes
        await pg.click('[data-a=sound]'); await pg.wait_for_selector('#som-bip')
        assert await pg.is_visible('#som-notif'), 'sem opção de notificação'
        await asyncio.sleep(0.6); await pg.screenshot(path=SHOTS+'som-folha.png')
        await pg.click('[data-a=som-teste]')
        await pg.uncheck('#som-bip')
        assert await pg.evaluate("localStorage.getItem('mt.sound')") == 'false'
        await pg.uncheck('#som-notif')
        prof = [r for r in fake.tables['profiles']][-1]
        await asyncio.sleep(0.5)
        print('notif salvo:', prof.get('notif'))
        assert (prof.get('notif') or {}).get('descanso') is False
        await pg.click('[data-a=close]')
        assert 'off' in (await pg.get_attribute('[data-a=sound]', 'class'))

        # 4) com a notificação desligada, um novo descanso não agenda aviso
        n = len([c for c in fake.fn_calls if c['tipo']=='notificar:descanso'])
        await pg.click('#set-0-1 .chk'); await pg.wait_for_selector('#rest:not([hidden])'); await asyncio.sleep(1)
        assert len([c for c in fake.fn_calls if c['tipo']=='notificar:descanso']) == n, 'agendou mesmo desligado'

        # 5) opção na tela de notificações
        print('ERROS', erros)
        assert not erros
        await b.close()
asyncio.run(main())
