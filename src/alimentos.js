// Tabela pequena de alimentos (valores por 100 g ou 100 ml, base TACO/rótulos comuns)
// e leitura de itens escritos em português: "150 a 200 g de arroz", "2 ovos", "1 banana".
// un = gramas de 1 unidade (1 ovo, 1 pão, 1 banana, 1 dose de whey...).
const T = [
  { n: 'água', re: /(^|\s)agua\b/, un: 200, kcal: 0, p: 0, c: 0, g: 0 },
  { n: 'pasta de amendoim', re: /pasta de amendoim|manteiga de amendoim/, un: 15, kcal: 588, p: 24, c: 20, g: 50 },
  { n: 'pão francês', re: /pao frances|paozinho|pao de sal/, un: 50, kcal: 300, p: 8, c: 58.6, g: 3.1 },
  { n: 'pão de forma', re: /pao (de forma|integral)/, un: 25, kcal: 253, p: 9.4, c: 49.9, g: 3.7 },
  { n: 'tapioca', re: /tapioca/, un: 50, kcal: 240, p: 0, c: 60, g: 0 },
  { n: 'cuscuz', re: /cuscuz/, un: 100, kcal: 113, p: 2.2, c: 25.3, g: 0.7 },
  { n: 'clara de ovo', re: /claras?/, un: 33, kcal: 52, p: 10.9, c: 0.7, g: 0.2 },
  { n: 'ovo', re: /\bovos?\b/, un: 50, kcal: 146, p: 13.3, c: 0.6, g: 9.5 },
  { n: 'requeijão', re: /requeij/, un: 30, kcal: 257, p: 9.6, c: 2.4, g: 23.4 },
  { n: 'queijo', re: /queijo|mussarela|muçarela/, un: 20, kcal: 330, p: 22.6, c: 3, g: 25.2 },
  { n: 'iogurte natural', re: /iogurte/, un: 170, kcal: 51, p: 4.1, c: 1.9, g: 3 },
  { n: 'leite', re: /\bleite\b/, un: 200, kcal: 61, p: 3.2, c: 4.7, g: 3.3 },
  { n: 'whey', re: /whey/, un: 30, kcal: 400, p: 80, c: 10, g: 5 },
  { n: 'banana', re: /banana/, un: 90, kcal: 98, p: 1.3, c: 26, g: 0.1 },
  { n: 'maçã', re: /\bmaca\b/, un: 130, kcal: 56, p: 0.3, c: 15.2, g: 0 },
  { n: 'mamão', re: /mamao/, un: 150, kcal: 40, p: 0.5, c: 10.4, g: 0.1 },
  { n: 'aveia', re: /aveia/, un: 15, kcal: 394, p: 13.9, c: 66.6, g: 8.5 },
  { n: 'granola', re: /granola/, un: 30, kcal: 421, p: 10, c: 66, g: 13 },
  { n: 'mel', re: /\bmel\b/, un: 15, kcal: 309, p: 0, c: 84, g: 0 },
  { n: 'arroz', re: /arroz/, un: 100, kcal: 128, p: 2.5, c: 28.1, g: 0.2 },
  { n: 'feijão', re: /feijao/, un: 100, kcal: 76, p: 4.8, c: 13.6, g: 0.5 },
  { n: 'macarrão', re: /macarrao|massa\b/, un: 100, kcal: 102, p: 3.4, c: 19.9, g: 1.2 },
  { n: 'batata-doce', re: /batata[ -]doce/, un: 100, kcal: 77, p: 0.6, c: 18.4, g: 0.1 },
  { n: 'batata', re: /batata/, un: 100, kcal: 52, p: 1.2, c: 11.9, g: 0 },
  { n: 'mandioca', re: /mandioca|aipim|macaxeira/, un: 100, kcal: 125, p: 0.6, c: 30.1, g: 0.3 },
  { n: 'frango', re: /frango|peito de frango/, un: 100, kcal: 159, p: 32, c: 0, g: 2.5 },
  { n: 'patinho', re: /patinho|carne (bovina|moida|vermelha|magra)|\bcarne\b|alcatra|coxao/, un: 100, kcal: 219, p: 35.9, c: 0, g: 7.3 },
  { n: 'peixe', re: /tilapia|peixe|merluza/, un: 100, kcal: 96, p: 20, c: 0, g: 1.7 },
  { n: 'atum', re: /atum/, un: 120, kcal: 118, p: 26, c: 0, g: 1 },
  { n: 'salada', re: /salada|alface|tomate|legumes|verduras|brocolis|cenoura|abobrinha/, un: 100, kcal: 22, p: 1.3, c: 4, g: 0.2 },
  { n: 'azeite', re: /azeite|oleo/, un: 8, kcal: 884, p: 0, c: 0, g: 100 },
];
const sem = (t) => String(t || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '');
const numero = (s) => Number(String(s).replace(',', '.'));

// Devolve { alimento, gramas, kcal, p, c, g, estimado, opcional } ou null se não reconhecer.
export function analisarItem(texto) {
  const t = sem(texto);
  if (!t.trim()) return null;
  const opcional = /se (ainda )?(estiver|tiver|sentir) (com )?fome|opcional|se quiser/.test(t);
  // alimento: o primeiro que aparece no texto ("frango ou patinho" -> frango)
  let ali = null, pos = Infinity;
  for (const a of T) { const m = t.match(a.re); if (m && m.index < pos) { ali = a; pos = m.index; } }
  if (!ali) return opcional ? { alimento: null, opcional: true, kcal: 0, p: 0, c: 0, g: 0 } : null;
  let gramas = null, estimado = false;
  const faixa = t.match(/(\d+(?:[.,]\d+)?)\s*(?:a|-|–|ou)\s*(\d+(?:[.,]\d+)?)\s*(kg|g|gr|gramas|ml|l)\b/);
  const peso = t.match(/(\d+(?:[.,]\d+)?)\s*(kg|g|gr|gramas|ml|l)\b/);
  const colher = t.match(/(\d+(?:[.,]\d+)?|meia|uma|duas|tres)?\s*colher(?:es)?\s*(?:\(?de\s*)?(sopa|cha|sobremesa)?/);
  const conta = t.match(/^\s*(\d+(?:[.,]\d+)?|meia|meio|uma|um|duas|dois|tres)\b/);
  const pal = { meia: 0.5, meio: 0.5, uma: 1, um: 1, duas: 2, dois: 2, tres: 3 };
  const mult = (u) => (u === 'kg' || u === 'l' ? 1000 : 1);
  if (faixa) { gramas = (numero(faixa[1]) + numero(faixa[2])) / 2 * mult(faixa[3]); }
  else if (peso) { gramas = numero(peso[1]) * mult(peso[2]); }
  else if (colher && /colher/.test(t)) {
    const q = colher[1] ? (pal[colher[1]] ?? numero(colher[1])) : 1;
    gramas = q * (colher[2] === 'cha' ? 5 : colher[2] === 'sobremesa' ? 10 : 15);
  } else if (conta) { gramas = (pal[conta[1]] ?? numero(conta[1])) * ali.un; }
  else { gramas = ali.un; estimado = true; }
  if (!Number.isFinite(gramas) || gramas <= 0) { gramas = ali.un; estimado = true; }
  const f = gramas / 100;
  return { alimento: ali.n, gramas: Math.round(gramas), kcal: ali.kcal * f, p: ali.p * f, c: ali.c * f, g: ali.g * f, estimado, opcional };
}

// Soma de uma lista de itens (texto). Itens opcionais e não reconhecidos não entram.
export function somarItens(itens) {
  const tot = { kcal: 0, p: 0, c: 0, g: 0, desconhecidos: [] , estimados: [] };
  (itens || []).forEach((txt) => {
    const a = analisarItem(txt);
    if (!a) { if (String(txt || '').trim()) tot.desconhecidos.push(txt); return; }
    if (a.opcional) return;
    if (a.estimado) tot.estimados.push(txt);
    tot.kcal += a.kcal; tot.p += a.p; tot.c += a.c; tot.g += a.g;
  });
  return tot;
}
