# Apple Watch: chave do atalho, botão de puxar batimentos e batimentos no histórico.
import asyncio, sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ambiente import *
from playwright.async_api import async_playwright
from fake_supabase import Fake, BASE

IPHONE = 'Mozilla/5.0 (iPhone; CPU iPhone OS 18_2 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/18.2 Mobile/15E148 Safari/604.1'

async def main():
    fake = Fake(); erros = []
    async with async_playwright() as p:
        b = await p.chromium.launch(**LANCAR)
        ctx = await b.new_context(viewport={'width':390,'height':844}, user_agent=IPHONE)
        await ctx.grant_permissions(['clipboard-read','clipboard-write'], origin=APP.rstrip('/'))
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

        # 0) sem chave ainda: o treino salvo leva para a configuração
        await pg.click('[data-a=start]'); await pg.wait_for_selector('#set-0-0')
        await pg.click('#set-0-0 .chk'); await pg.click('[data-a=rest-skip]'); await pg.click('[data-a=finish]'); await pg.click('[data-a=save]')
        await pg.wait_for_selector('#sheet [data-a=watch]', timeout=10000); await pg.click('[data-a=close]')
        await pg.click('#nav-treinos'); await pg.click('[data-a=tr-tab][data-t=historico]')
        await pg.click('[data-a=hist]'); await pg.wait_for_selector('#sheet [data-a=watch]')
        await pg.click('#sheet [data-a=watch]'); await pg.wait_for_selector('[data-a=saude-chave]'); await pg.click('[data-a=close]')
        await pg.click('#nav-hoje') if await pg.query_selector('#nav-hoje') else None

        # 1) perfil > Apple Watch > gerar chave
        await pg.click('[data-a=perfil]'); await pg.click('[data-a=watch]'); await pg.wait_for_selector('[data-a=saude-chave]')
        await pg.click('[data-a=saude-chave]'); await pg.wait_for_selector('#saude-chave')
        assert await pg.input_value('#saude-chave') == 'chave-teste-1234567890abc'
        await pg.click('[data-a=copiar][data-v="chave-teste-1234567890abc"]')
        assert await pg.evaluate('navigator.clipboard.readText()') == 'chave-teste-1234567890abc'
        url = await pg.get_attribute('[data-a=copiar]:not([data-v^=chave])', 'data-v'); print('url:', url)
        assert url.endswith('/functions/v1/saude')
        await asyncio.sleep(0.5); await pg.screenshot(path=SHOTS+'watch-folha.png', full_page=False)
        await pg.click('[data-a=close]')

        # 2) treino salvo mostra o botão de puxar batimentos
        await pg.click('[data-a=start]'); await pg.wait_for_selector('#set-0-0')
        await pg.click('#set-0-0 .chk'); await pg.click('[data-a=rest-skip]'); await pg.click('[data-a=finish]'); await pg.click('[data-a=save]')
        await pg.wait_for_selector('[data-a=saude-run]', timeout=10000)
        href = await pg.get_attribute('[data-a=saude-run]', 'href'); print('href:', href)
        assert href == 'shortcuts://run-shortcut?name=Meus%20Treinos'
        # simula o atalho: marca a espera, grava no "banco" e volta ao app
        await pg.evaluate("document.querySelector('[data-a=saude-run]').setAttribute('href','#')")
        await pg.click('[data-a=saude-run]')
        await asyncio.sleep(1)
        sid = fake.tables['sessions'][-1]['id']
        fake.tables['sessions'][-1]['saude'] = {'fc_med': 128, 'fc_max': 162, 'kcal': 412, 'n': 300, 'fonte': 'apple', 'em': time.strftime('%Y-%m-%dT%H:%M:%S.000Z', time.gmtime())}
        await pg.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        await pg.wait_for_function("()=>/128 bpm/.test(document.querySelector('#toast')?.textContent||'')", timeout=12000)
        print('toast:', await pg.text_content('#toast'))

        # 3) histórico mostra os batimentos
        await pg.click('[data-a=close]')
        await pg.click('#nav-treinos'); await pg.click('[data-a=tr-tab][data-t=historico]')
        await pg.click(f'[data-a=hist][data-id="{sid}"]'); await pg.wait_for_selector('.sheet .dex')
        det = await pg.inner_text('#sheet'); print('detalhe tem saude:', '128 bpm' in det)
        assert '128 bpm' in det and '412 kcal' in det
        print('ERROS', erros)
        assert not erros
        await b.close()
asyncio.run(main())
