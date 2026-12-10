const porId = (id) => document.getElementById(id);
const inteiro = new Intl.NumberFormat("pt-BR");
const decimal = new Intl.NumberFormat("pt-BR", { maximumFractionDigits: 1 });
const duasCasas = new Intl.NumberFormat("pt-BR", {
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const monetario = new Intl.NumberFormat("pt-BR", { style: "currency", currency: "BRL" });
const percentual = new Intl.NumberFormat("pt-BR", {
  style: "percent",
  minimumFractionDigits: 2,
  maximumFractionDigits: 2,
});
const eixoPercentual = new Intl.NumberFormat("pt-BR", { style: "percent", maximumFractionDigits: 1 });
const meses = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"];
const moeda = (centavos) => monetario.format(centavos / 100);
const proporcao = (numerador, total) => total ? numerador / total : null;
const taxa = (valor) => valor === null ? "—" : percentual.format(valor);

const paginas = {
  comercial: { titulo: "Visão comercial", contexto: "Mercadorias em pedidos entregues" },
  entregas: { titulo: "Entregas e experiência", contexto: "Prazo prometido e avaliações em pedidos" },
};
const intervalos = {
  todos: "janeiro de 2017 a agosto de 2018",
  2017: "janeiro a dezembro de 2017",
  2018: "janeiro a agosto de 2018",
};
const ano = porId("ano");
const uf = porId("uf");
const limpar = porId("limpar");
const mensagem = porId("estado");
const tentar = porId("tentar");
const links = document.querySelectorAll("[data-pagina]");
let dados;
let selecao;

function mesCurto(mes) {
  const [anoTexto, numero] = mes.split("-");
  return meses[Number(numero) - 1] + "/" + anoTexto.slice(-2);
}

function escala(maximo) {
  if (!maximo) return [0, 1, 2, 3, 4];
  const ordem = 10 ** Math.floor(Math.log10(maximo / 4));
  const unidade = [1, 2, 2.5, 5, 10].find((fator) => fator * ordem >= maximo / 4) * ordem;
  return Array.from({ length: Math.ceil(maximo / unidade) + 1 }, (_, indice) => indice * unidade);
}

function criarGrafico(figura, escreverEixo) {
  const canvas = figura.querySelector("canvas");
  const contexto = canvas.getContext("2d");
  const leitura = figura.querySelector("output");
  let pontos = [];
  let posicoes = [];
  let ativo = -1;

  function desenhar() {
    const largura = canvas.clientWidth;
    const altura = canvas.clientHeight;
    if (!largura || !altura || !contexto) return;

    const densidade = Math.min(window.devicePixelRatio || 1, 2);
    canvas.width = Math.round(largura * densidade);
    canvas.height = Math.round(altura * densidade);
    contexto.setTransform(densidade, 0, 0, densidade, 0, 0);
    const estilo = getComputedStyle(document.body);
    const cor = estilo.getPropertyValue("--accent").trim();
    contexto.font = "12px system-ui";
    const valores = pontos.filter((ponto) => ponto.valor !== null).map((ponto) => ponto.valor);
    if (!valores.length) {
      contexto.fillStyle = estilo.getPropertyValue("--suave").trim();
      contexto.fillText("Sem registros para este recorte.", 0, 30);
      posicoes = [];
      return;
    }

    const maximo = Math.max(...valores);
    const graduacoes = maximo === 0 ? [0] : escala(maximo);
    const escalaY = graduacoes.at(-1) || 1;
    const margem = Math.ceil(Math.max(...graduacoes.map((valor) => contexto.measureText(escreverEixo(valor)).width))) + 12;
    const direita = largura - 20;
    const topo = 20;
    const base = altura - 38;
    const y = (valor) => base - (valor / escalaY) * (base - topo);
    const x = (indice) => pontos.length === 1
      ? (margem + direita) / 2
      : margem + (indice / (pontos.length - 1)) * (direita - margem);

    contexto.strokeStyle = estilo.getPropertyValue("--linha").trim();
    contexto.fillStyle = estilo.getPropertyValue("--suave").trim();
    contexto.textAlign = "right";
    contexto.textBaseline = "middle";
    contexto.lineWidth = 1;
    for (const valor of graduacoes) {
      contexto.beginPath();
      contexto.moveTo(margem, y(valor));
      contexto.lineTo(direita, y(valor));
      contexto.stroke();
      contexto.fillText(escreverEixo(valor), margem - 8, y(valor));
    }

    contexto.textAlign = "center";
    const intervalo = Math.max(1, Math.ceil(pontos.length / Math.max(2, Math.floor((direita - margem) / 55))));
    pontos.forEach((ponto, indice) => {
      const ultimo = pontos.length - 1;
      if (indice === ultimo || (indice % intervalo === 0 && ultimo - indice >= intervalo)) {
        const r = Math.max(23, Math.min(x(indice), largura - 23));
        contexto.fillText(mesCurto(ponto.mes), r, base + 23);
      }
    });

    posicoes = pontos.map((_, indice) => x(indice));
    contexto.strokeStyle = cor;
    contexto.fillStyle = cor;
    contexto.lineWidth = 2.5;
    contexto.lineJoin = "round";
    contexto.beginPath();
    let anterior = false;
    pontos.forEach((ponto, indice) => {
      if (ponto.valor !== null) {
        if (anterior) contexto.lineTo(x(indice), y(ponto.valor));
        else contexto.moveTo(x(indice), y(ponto.valor));
      }
      anterior = ponto.valor !== null;
    });
    contexto.stroke();
    pontos.forEach((ponto, indice) => {
      if (ponto.valor === null) return;
      contexto.beginPath();
      contexto.arc(x(indice), y(ponto.valor), indice === ativo ? 5 : 2.5, 0, Math.PI * 2);
      contexto.fill();
    });
  }

  function apontar(evento) {
    if (!posicoes.length) return;
    const x = evento.clientX - canvas.getBoundingClientRect().left;
    let proximo = 0;
    posicoes.forEach((posicao, indice) => {
      if (Math.abs(posicao - x) < Math.abs(posicoes[proximo] - x)) proximo = indice;
    });
    if (proximo === ativo) return;
    ativo = proximo;
    const ponto = pontos[ativo];
    leitura.textContent = mesCurto(ponto.mes) + " · " + ponto.texto;
    desenhar();
  }

  function soltar() {
    ativo = -1;
    leitura.textContent = "";
    desenhar();
  }

  canvas.addEventListener("pointermove", apontar);
  canvas.addEventListener("pointerdown", apontar);
  canvas.addEventListener("pointerleave", soltar);
  new ResizeObserver(desenhar).observe(figura);
  return (serie) => {
    pontos = serie;
    soltar();
  };
}

function tabela(destino, cabecalhos, valores) {
  function linha(tag, textos) {
    const tr = document.createElement("tr");
    for (const texto of textos) {
      const celula = document.createElement(tag);
      if (tag === "th") celula.scope = "col";
      celula.textContent = texto;
      tr.append(celula);
    }
    return tr;
  }
  const elemento = document.createElement("table");
  elemento.createTHead().append(linha("th", cabecalhos));
  const corpo = elemento.createTBody();
  for (const valoresDaLinha of valores) corpo.append(linha("td", valoresDaLinha));
  destino.replaceChildren(elemento);
}

function barras(destino, itens, maximo, mensagemVazia) {
  if (!itens.length) {
    const aviso = document.createElement("li");
    aviso.className = "sem-dados";
    aviso.textContent = mensagemVazia;
    destino.replaceChildren(aviso);
    return;
  }
  const linhas = itens.map(({ rotulo, valor, exibicao, detalhe }) => {
    const li = document.createElement("li");
    li.className = "barra-grafico";
    const nome = document.createElement("span");
    nome.className = "rotulo";
    nome.textContent = rotulo;
    const trilha = document.createElement("span");
    trilha.className = "trilha";
    trilha.setAttribute("aria-hidden", "true");
    const faixa = document.createElement("span");
    faixa.style.setProperty("--largura", (maximo ? (valor || 0) / maximo * 100 : 0) + "%");
    trilha.append(faixa);
    const medida = document.createElement("span");
    medida.className = "valor";
    medida.textContent = exibicao;
    li.append(nome, trilha, medida);
    if (detalhe) {
      const contagem = document.createElement("span");
      contagem.className = "linha-contagem";
      contagem.textContent = detalhe;
      li.append(contagem);
    }
    return li;
  });
  destino.replaceChildren(...linhas);
}

const renderVendas = criarGrafico(porId("vendas-mensais"), (valor) => decimal.format(valor));
const renderAtrasos = criarGrafico(porId("atrasos-mensais"), (valor) => eixoPercentual.format(valor));

function renderComercial({ mercadorias_centavos: centavos, pedidos, serie, categorias }) {
  const total = centavos >= 100_000_000
    ? "R$ " + duasCasas.format(centavos / 100_000_000) + " mi"
    : moeda(centavos);
  porId("total-mercadorias").textContent = total;
  porId("total-mercadorias").title = moeda(centavos);
  porId("total-pedidos").textContent = inteiro.format(pedidos);
  porId("ticket").textContent = pedidos ? moeda(centavos / pedidos) : "—";
  renderVendas(serie.map(([mes, valor]) => ({
    mes,
    valor: pedidos ? valor / 100_000 : null,
    texto: moeda(valor),
  })));
  tabela(porId("tabela-vendas"), ["Mês da compra", "Valor das mercadorias"], serie.map(([mes, valor]) => [
    mesCurto(mes), moeda(valor),
  ]));
  const maisVendidas = categorias.slice(0, 8).map(([rotulo, valor]) => ({
    rotulo,
    valor,
    exibicao: moeda(valor),
  }));
  barras(porId("categorias"), maisVendidas, maisVendidas[0]?.valor, "Sem pedidos entregues neste recorte.");
}

function renderEntregas({ total, atrasos, prazo_mediano, serie, ufs, avaliacoes }) {
  porId("taxa-atraso").textContent = taxa(proporcao(atrasos, total));
  porId("prazo").textContent = prazo_mediano === null
    ? "—"
    : decimal.format(prazo_mediano) + (prazo_mediano === 1 ? " dia" : " dias");
  porId("total-entregas").textContent = inteiro.format(total);
  renderAtrasos(serie.map(([mes, base, atraso]) => ({
    mes,
    valor: proporcao(atraso, base),
    texto: base ? taxa(proporcao(atraso, base)) + " de " + inteiro.format(base) + " entregas" : "Sem entregas com datas válidas",
  })));
  tabela(porId("tabela-atrasos"), ["Mês da compra", "Entregas válidas", "Atrasos", "Taxa"], serie.map(([mes, base, atraso]) => [
    mesCurto(mes), inteiro.format(base), inteiro.format(atraso), taxa(proporcao(atraso, base)),
  ]));
  const estados = ufs.slice(0, 7).map(([rotulo, base, valor]) => ({
    rotulo,
    valor,
    exibicao: inteiro.format(valor) + " · " + taxa(proporcao(valor, base)),
  }));
  barras(porId("estados-atraso"), estados, estados[0]?.valor, "Sem atrasos registrados neste recorte.");
  const notas = [["Atrasou", avaliacoes.atrasou], ["No prazo", avaliacoes.no_prazo]].map(
    ([rotulo, { validas, notas_baixas }]) => {
      const valor = proporcao(notas_baixas, validas);
      return {
        rotulo, valor, exibicao: taxa(valor),
        detalhe: validas ? inteiro.format(notas_baixas) + " de " + inteiro.format(validas) + " avaliações" : "Sem avaliações válidas",
      };
    },
  );
  barras(porId("notas"), notas, 1, "Sem avaliações válidas neste recorte.");
}

function lerUrl() {
  const parametros = new URLSearchParams(location.search);
  const anoDaUrl = parametros.get("ano");
  const ufDaUrl = parametros.get("uf");
  return {
    visao: parametros.get("visao") === "entregas" ? "entregas" : "comercial",
    ano: dados.anos.map(String).includes(anoDaUrl) ? anoDaUrl : "todos",
    uf: dados.ufs.includes(ufDaUrl) ? ufDaUrl : "todos",
  };
}

function urlDoEstado(estado) {
  const url = new URL(location.href);
  url.search = "";
  url.hash = "";
  if (estado.visao === "entregas") url.searchParams.set("visao", estado.visao);
  if (estado.ano !== "todos") url.searchParams.set("ano", estado.ano);
  if (estado.uf !== "todos") url.searchParams.set("uf", estado.uf);
  return url;
}

function renderizar() {
  const { visao, ano: anoAtivo, uf: ufAtiva } = selecao;
  const texto = paginas[visao];
  const recorte = dados.paineis[anoAtivo + "|" + ufAtiva];
  document.body.dataset.visao = visao;
  document.title = texto.titulo + " | Olist";
  porId("titulo").textContent = texto.titulo;
  porId("periodo").textContent = texto.contexto + " · " + intervalos[anoAtivo] + (ufAtiva === "todos" ? "" : " · " + ufAtiva);
  ano.value = anoAtivo;
  uf.value = ufAtiva;
  limpar.hidden = anoAtivo === "todos" && ufAtiva === "todos";
  porId("comercial").hidden = visao !== "comercial";
  porId("entregas").hidden = visao !== "entregas";
  for (const link of links) {
    link.href = urlDoEstado({ ...selecao, visao: link.dataset.pagina });
    if (link.dataset.pagina === visao) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  if (visao === "comercial") renderComercial(recorte.comercial);
  else renderEntregas(recorte.entregas);
}

function alterarFiltros(novoAno, novaUf) {
  selecao = { ...selecao, ano: novoAno, uf: novaUf };
  history.replaceState(null, "", urlDoEstado(selecao));
  renderizar();
}

async function iniciar() {
  tentar.hidden = true;
  mensagem.hidden = false;
  mensagem.textContent = "Carregando os indicadores.";
  try {
    const resposta = await fetch("./dados.json");
    if (!resposta.ok) throw new Error("Dados indisponíveis");
    dados = await resposta.json();
    ano.replaceChildren(new Option("Todos os anos", "todos"), ...dados.anos.map((valor) => new Option(valor, valor)));
    uf.replaceChildren(new Option("Todas as UFs", "todos"), ...dados.ufs.map((valor) => new Option(valor, valor)));
    selecao = lerUrl();
    renderizar();
    ano.disabled = false;
    uf.disabled = false;
    mensagem.hidden = true;
  } catch (erro) {
    console.error(erro);
    dados = undefined;
    porId("comercial").hidden = true;
    porId("entregas").hidden = true;
    mensagem.textContent = "Os indicadores estão indisponíveis. Tente carregar os dados novamente.";
    tentar.hidden = false;
  }
}

for (const link of links) {
  link.addEventListener("click", (evento) => {
    if (!dados || evento.button !== 0 || evento.ctrlKey || evento.metaKey || evento.shiftKey || evento.altKey) return;
    evento.preventDefault();
    if (selecao.visao === link.dataset.pagina) return;
    selecao = { ...selecao, visao: link.dataset.pagina };
    history.pushState(null, "", urlDoEstado(selecao));
    renderizar();
  });
}
ano.addEventListener("change", () => alterarFiltros(ano.value, uf.value));
uf.addEventListener("change", () => alterarFiltros(ano.value, uf.value));
limpar.addEventListener("click", () => {
  alterarFiltros("todos", "todos");
  ano.focus();
});
window.addEventListener("popstate", () => {
  if (dados) {
    selecao = lerUrl();
    renderizar();
  }
});
tentar.addEventListener("click", iniciar);
iniciar();
