# Dieta: montar o plano, marcar refeições (comi, comi diferente, pulei) e ver no resumo.
import asyncio, sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ambiente import *
from playwright.async_api import async_playwright
from fake_supabase import Fake, BASE

async def main():
    fake = Fake(); erros = []
    async with async_playwright() as p:
        b = await p.chromium.launch(**LANCAR)
        ctx = await b.new_context(viewport={'width':390,'height':844})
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

        # 1) sem plano: o módulo convida a montar
        await pg.click('[data-mod=dieta] [data-a=dieta-editar]'); await pg.wait_for_selector('#de-sheet')
        assert await pg.locator('.de-r').count() == 4
        await pg.fill('#de-n-0', 'Café da manhã'); await pg.fill('#de-h-0', '08:30')
        await pg.fill('#de-i-0', '1 pão francês\n2 ovos\n15 g de requeijão\n1 banana')
        t0 = await pg.inner_text('#de-t-0'); print('café:', t0)
        assert '20 g' in t0 and '423' in t0
        await pg.fill('#de-i-1', '150 a 200 g de arroz\n120 g de filé de frango ou patinho moído\n1 banana')
        await pg.fill('#de-i-2', '1 banana\n30 g de aveia\n15 g de pasta de amendoim\nWhey\nÁgua ou leite')
        await pg.fill('#de-i-3', '150 a 200 g de arroz\n120 g de frango')
        await pg.click('[data-a=de-add]')
        await pg.fill('#de-h-4', '22:30'); await pg.fill('#de-n-4', 'Ceia'); await pg.fill('#de-i-4', '170 g de iogurte natural\n20 g de aveia\nPão se ainda estiver com fome\nxyz misterioso')
        t4 = await pg.inner_text('#de-t-4'); print('ceia:', t4); assert 'não reconheci: xyz misterioso' in t4
        print('total:', await pg.inner_text('#de-tot'))
        await pg.screenshot(path=SHOTS+'dieta-editor.png')
        await pg.click('[data-a=de-salvar]')
        await pg.wait_for_selector('#dieta-card')
        prof = fake.tables['profiles'][-1]; plano = prof.get('dieta')
        assert plano and len(plano['refeicoes']) == 5 and plano['refeicoes'][-1]['nome'] == 'Ceia', plano
        print('módulo:', (await pg.inner_text('#dieta-card')).replace('\n', ' | '))

        # 2) marcar pelo botão rápido e pela lista
        if await pg.query_selector('#dieta-card [data-a=ref-ok]'):
            await pg.click('#dieta-card [data-a=ref-ok]')
        await pg.click('#dieta-card [data-a=dieta]'); await pg.wait_for_selector('#dt-sheet')
        ids = [r['id'] for r in plano['refeicoes']]
        await pg.click(f'#dt-sheet .dt-b[data-id="{ids[1]}"]'); await pg.wait_for_selector('[data-a=ref-outro-abrir]')
        await pg.click('[data-a=ref-outro-abrir]'); await pg.fill('#ref-obs', 'Marmita de carne com feijão'); await pg.click('[data-a=ref-outro]')
        await pg.wait_for_selector('#dt-sheet .dt-r.outro')
        await pg.click(f'#dt-sheet .dt-b[data-id="{ids[4]}"]'); await pg.click('[data-a=ref-pulei]'); await pg.wait_for_selector('#dt-sheet .dt-r.pulei')
        livre = [i for i in (ids[0], ids[2], ids[3]) if await pg.get_attribute(f'#dt-sheet .dt-ck[data-id="{i}"]', 'aria-pressed') == 'false'][0]
        marcadas_antes = [i for i in (ids[0], ids[2], ids[3]) if i != livre and await pg.get_attribute(f'#dt-sheet .dt-ck[data-id="{i}"]', 'aria-pressed') == 'true']
        print('rápido marcou:', marcadas_antes)
        assert len(marcadas_antes) == 1
        await pg.click(f'#dt-sheet .dt-ck[data-id="{livre}"]'); await pg.wait_for_selector(f'#dt-sheet .dt-ck[data-id="{livre}"][aria-pressed=true]')
        tot = await pg.inner_text('#dt-sheet .dt-tot'); print('totais:', tot.replace('\n', ' '))
        await asyncio.sleep(1.2)
        await pg.screenshot(path=SHOTS+'dieta-dia.png')
        dd = fake.tables['dieta_dias']; print('salvo:', json.dumps(dd[-1]['marcas'], ensure_ascii=False)[:200] if dd else None)
        assert dd and dd[-1]['marcas'][ids[1]]['s'] == 'outro' and dd[-1]['marcas'][ids[4]]['s'] == 'pulei' and dd[-1]['marcas'][livre]['s'] == 'ok'

        # 3) desmarcar e ver ontem
        await pg.click(f'#dt-sheet .dt-ck[data-id="{livre}"]'); await pg.wait_for_selector(f'#dt-sheet .dt-ck[data-id="{livre}"][aria-pressed=false]')
        await pg.click('#dt-sheet [data-a=dieta-dia]:has-text("ontem")'); await pg.wait_for_selector('#dt-sheet h2:has-text("Dieta ·")')
        await pg.click('[data-a=close]')

        # 4) recarregar: tudo continua; resumo da evolução mostra a dieta
        await pg.reload(); await pg.wait_for_selector('#dieta-card')
        print('após recarregar:', (await pg.inner_text('#dieta-card')).replace('\n', ' | '))
        await pg.click('#nav-evolucao'); await pg.wait_for_selector('.rt')
        assert await pg.query_selector('.rt[data-a=dieta]'), 'sem bloco de dieta na evolução'
        print('evolução:', (await pg.inner_text('.rt[data-a=dieta]')).replace('\n', ' '))
        print('ERROS', erros)
        assert not erros
        await b.close()
asyncio.run(main())
