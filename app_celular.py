



import os
import re
import json
import base64
import urllib.parse
import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI
from anthropic import Anthropic

PASTA_APP = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_BIBLIOTECA = os.path.join(PASTA_APP, "biblioteca_8_bornes_lcbasic_v8.json")
ARQUIVO_LOGO = os.path.join(PASTA_APP, "logo_app.png")

# ==============================================================================
# CONFIGURAÇÕES VISUAIS DO APP NO CELULAR (MODO HISTÓRICO + IDENTIDADE RODAPÉ)
# ==============================================================================
st.set_page_config(
    page_title="Meu Segredo Emocional",
    page_icon=ARQUIVO_LOGO if os.path.exists(ARQUIVO_LOGO) else "🔒",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
    #MainMenu, footer, header, .stDeployButton, div[data-testid="stToolbar"],
    div[data-testid="stDecoration"], div[data-testid="stStatusWidget"] {
        visibility: hidden !important;
        display: none !important;
    }

    div[data-testid="InputInstructions"] {
        display: none !important;
    }

    /* Barra inferior FIXA e OPACA com Logotipo e Nome quebrado à esquerda */
    .barra-rodape-marca {
        position: fixed !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        width: 100% !important;
        z-index: 2147483647 !important;
        background-color: #ffffff !important;
        color: #111111 !important;
        border-top: 1px solid rgba(128, 128, 128, 0.25) !important;
        padding: 0.45rem 0.9rem 0.5rem 0.9rem !important;
        box-shadow: 0 -2px 8px rgba(0,0,0,0.06) !important;
    }
    @media (prefers-color-scheme: dark) {
        .barra-rodape-marca {
            background-color: #0e1117 !important;
            color: #fafafa !important;
        }
    }

    /* Topo livre e folga inferior para a caixa de texto parar acima da barra */
    .block-container {
        padding-top: 0.65rem !important;
        padding-bottom: 6.8rem !important;
    }

    div[data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 0.35rem !important;
        align-items: stretch !important;
    }
    div[data-testid="stHorizontalBlock"] > div {
        min-width: 0 !important;
    }

    /* Seletor superior dividido em 2 lados (Com Histórico vs Sem Histórico) */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 14px !important;
        padding: 0.3rem 0.35rem !important;
        margin-bottom: 0.55rem !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] button {
        border-radius: 12px !important;
        height: auto !important;
        min-height: 2.3rem !important;
        padding: 0.25rem 0.35rem !important;
        font-size: 0.72rem !important;
        line-height: 1.15 !important;
        white-space: normal !important;
    }
    .legenda-modo {
        font-size: 0.66rem;
        line-height: 1.2;
        opacity: 0.78;
        text-align: center;
        margin-top: 0.22rem;
        padding: 0 0.15rem;
    }

    /* Caixa única de entrada logo acima da barra da marca */
    div[data-testid="stForm"] {
        border: 1px solid rgba(128, 128, 128, 0.35) !important;
        border-radius: 22px !important;
        padding: 0.45rem 0.6rem 0.45rem 0.6rem !important;
        background-color: var(--secondary-background-color) !important;
        box-shadow: 0 2px 8px rgba(0,0,0,0.06) !important;
    }
    div[data-testid="stForm"] textarea {
        border: none !important;
        background: transparent !important;
        box-shadow: none !important;
        padding: 0.2rem 0.2rem !important;
        font-size: 1rem !important;
        min-height: 2.3rem !important;
    }
    div[data-testid="stForm"] button {
        border-radius: 999px !important;
        height: 2.2rem !important;
        min-height: 2.2rem !important;
        padding: 0 0.3rem !important;
        font-size: 1rem !important;
    }
    </style>
""", unsafe_allow_html=True)

@st.cache_data
def carregar_logo_b64():
    if os.path.exists(ARQUIVO_LOGO):
        with open(ARQUIVO_LOGO, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
    return ""

LOGO_DATA_URI = carregar_logo_b64()

if LOGO_DATA_URI:
    components.html(
        f"""
        <script>
        const doc = window.parent.document;
        doc.querySelectorAll("link[rel*='icon']").forEach(el => el.remove());
        ['icon', 'shortcut icon', 'apple-touch-icon'].forEach(rel => {{
            const link = doc.createElement('link');
            link.rel = rel;
            link.type = 'image/png';
            link.href = '{LOGO_DATA_URI}';
            doc.head.appendChild(link);
        }});
        </script>
        """,
        height=0
    )
H = "https://"
PROVEDORES = {
    "Google Gemini (Grátis no AI Studio)": {
        "base_url": H + "generativelanguage" + ".googleapis" + ".com/v1beta/openai/",
        "modelo": "gemini-3.5-flash-lite",
        "tipo": "openai_compat",
        "link": H + "aistudio" + ".google" + ".com/apikey",
        "prefixo": "AIza",
        "aceita_multimodal": True
    },
    "ChatGPT / OpenAI": {
        "base_url": H + "api" + ".openai" + ".com/v1",
        "modelo": "gpt-4o-mini",
        "tipo": "openai_compat",
        "link": H + "platform" + ".openai" + ".com/api-keys",
        "prefixo": "sk-",
        "aceita_multimodal": True
    },
    "Claude / Anthropic": {
        "base_url": None,
        "modelo": "claude-3-5-haiku-latest",
        "tipo": "anthropic",
        "link": H + "console" + ".anthropic" + ".com/settings/keys",
        "prefixo": "sk-ant-",
        "aceita_multimodal": False
    },
    "DeepSeek": {
        "base_url": H + "api" + ".deepseek" + ".com",
        "modelo": "deepseek-chat",
        "tipo": "openai_compat",
        "link": H + "platform" + ".deepseek" + ".com/api_keys",
        "prefixo": "sk-",
        "aceita_multimodal": False
    },
    "Groq (Ultra rápido e grátis)": {
        "base_url": H + "api" + ".groq" + ".com/openai/v1",
        "modelo": "llama-3.3-70b-versatile",
        "tipo": "openai_compat",
        "link": H + "console" + ".groq" + ".com/keys",
        "prefixo": "gsk_",
        "aceita_multimodal": False
    }
}

# ==============================================================================
# IDENTIDADE OFICIAL DO MÉTODO LCBASIC (OBRA UNIFICADA COMPLETA — LIVROS I A V)
# ==============================================================================
IDENTIDADE_OFICIAL_LCBASIC = """
[IDENTIDADE DO ASSISTENTE E SÍNTESE CIENTÍFICA DA OBRA UNIFICADA — MÉTODO LCBASIC]
- Nome Coloquial do Assistente: Você se chama Lucas (orientador acolhedor e sereno do aplicativo Meu Segredo Emocional, facilitador da prática do Método LCBASIC).
- Propósito Prático Central (O que é na prática): O Método LCBASIC é um método prático para ensinar as pessoas a organizar a sua inteligência cortical, criando novos conhecimentos e expondo-se a novas experiências intencionais no Tempo Presente para construir novos caminhos neurais (sinaptogênese autodirigida) e abandonar os antigos caminhos reativos por desuso funcional.
- Sigla e Nome Completo: Método LCBASIC — Lucidez Cerebral Basal da Arquitetura Sistêmica Integrativa Cortical.
- Autor e Pesquisador-Chefe: Luiz Carlos Buso, Sociólogo e Pesquisador Independente (Praia Grande, SP, Brasil), obra matriz registrada na Fundação Biblioteca Nacional (EDA/FBN).
- Livro I (A Física do Organismo Vivo e a Arquitetura da Percepção): Explica a passagem cheia de atrito e a Estufa Biológica Parental até os 25 anos (analogias do geodo e da flor primavera/Bougainvillea), as Nove Mutações Estruturais sobre a psicologia clássica, a Arquitetura Trina do Neurônio como transdutor fractal no Quarteto Simétrico (Luz Y, Água H, Ar W e Jurisdição h), o Princípio de Landauer vs. Transdução Coerente (ITCs GABAérgicas, MMP-9 e Travão Vagal), o Governo Original que nasce pronto (7 circuitos primários), a Ínsula Anterior incorruptível (3 nós somáticos: peito/mediastino, mandíbula/masseter e postura + eixo intestino-cérebro), a Equação da Tela 3D (Exposição ao Fato + Arquivo do Fato + Tela 3D + Centro de Tomada de Decisão) e os Seis Fluxos Imagéticos (bifurcando o Fluxo 6 entre Perfeito Impossível e Perfeito Possível).
- Livro II (Ontogenia do Comando e o Campo das Doze Forças): Mapeia os Cinco Governadores (Mirim 0–12, Aprendiz 12–25, Inadequado >25, Sábio pós-colapso e Sênior), sua coexistência temática, a Voltagem das Quatro Instâncias da Tela 3D, o despertar da Herança Latente Interna, a Personalidade Dinâmica Adaptativa à Temporalidade, a Árvore Áurea Completa (Copa, Raiz e Tronco Central no Tempo Zero após as Seis Falências Perpendiculares), a Matriz dos Quinze Cruzamentos/Atritos Geométricos entre os Seis Eixos Dinâmicos, o Eixo Óptico-Atencional (Via Foveal vs. Via Periférica Panorâmica e Engenharia da Distração nos 200 ms), o Eixo Relacional (Asa da Fusão vs. Asa do Isolamento e as Três Zonas: Zona I individual, Zona II conjugal e Zona III Estufa Biológica) e o Eixo da Validação (Graça Vertical vs. Mérito Horizontal, Maquete do Tacho de Doce e Raiva do Merecimento).
- Livro III (Engenharia Clínica, Cronometria e Treinamento Executivo): Estabelece o Quarteto Operacional Inviolável em ordem cronométrica rígida (1. Conter e esfriar; 2. Auditar superfície e triar ameaças; 3. Quitar dívidas pelo Perdão Biofísico em 3 Atos; 4. Treinar desuso), a Equação da Força Total Entrópica FTE = (RI * 0,6) + (IP * 0,4), o Triplo Veto Inibitório (Estilo de Vida, Silêncio nos 200 ms e Respiração a 0,1 Hz) com as Quatro Alavancas Sensório-Motoras (Suspiro Fisiológico Duplo, Descompressão Mandibular, Propriocepção Plantar Paralela e Visão Panorâmica na Luz Presente), a Triagem Tripartida (Desfazer, Reinterpretar Contratos sem maquiar fatos, Manter), o Diário de Três Colunas Ex-Post, o Veto do Veto (liberação das potências natas), a Triagem de Ameaças Reais vs. Alarmes Falsos, o Protocolo Longitudinal de Treinamento de 8 Semanas + Manutenção Sênior (Sede Sináptica da Decisão), o critério entre Trabalho Proativo e fuga dopaminérgica e a calibração da Ínsula Anterior em 4 níveis.
- Livro IV, Epílogo & Artigos Complementares (Reciprocidade Adulta, Individuação Corregulatória e Ancoragem Gravitacional): Define a Ordem Social com Poder Distribuído vs. Vingança Autorreferente, o Gradiente de Desaceleração (30–60 min após o trabalho), a Virada Protetora Geracional (não-arraste reverso e legado como plataforma aberta), a Ética da Não-Denúncia (superando Denunciador e Salvador Passivo), as Sete Armadilhas do Radar Cortical Capturado e o catálogo ampliado (ARM-01 a ARM-28 / GAT-01 a GAT-12), a Dor Interoceptiva Sênior e expressão assertiva em primeira pessoa, a Individuação com Adultização Corregulatória (Estágio I: "Eu cuido de mim" com autonomia autonômica, funcional e financeira; Estágio II: expansão para Zona II, Zona III e Perfeito Possível), a Ancoragem Gravitacional Plantar contra a deformação temporal da Tela 3D e a convergência transcultural (Arca da Aliança/YHW+h, Platão/Estoicismo, Tradição Védica, Taoísmo e Semiótica de Peirce).
"""
# ==============================================================================
# CARREGAMENTO AUTOMÁTICO DOS 8 BORNES (.JSON) — TRIAGEM CONTEXTUAL 8 BLOCOS
# ==============================================================================
@st.cache_data
def carregar_bornes_fixos():
    bornes = {str(i): "" for i in range(1, 9)}
    if os.path.exists(ARQUIVO_BIBLIOTECA):
        with open(ARQUIVO_BIBLIOTECA, "r", encoding="utf-8") as f:
            dados = json.load(f)
            for i in range(1, 9):
                bornes[str(i)] = dados.get(str(i), "")
    return bornes

conteudo_bornes = carregar_bornes_fixos()

def triagem_inteligente_local(contexto_busca):
    blocos_candidatos = []
    for num_b in (1, 2, 5, 6, 7, 8):
        texto_b = conteudo_bornes.get(str(num_b), "").strip()
        if not texto_b:
            continue
        secoes = re.split(r'(?=\n?(?:CAP[ÍI]TULO|Cap[íi]tulo|LIVRO|EP[ÍI]LOGO|Parte \d+|SE[ÇC][ÃA]O|ARMADILHA|GAT-\d+|ARM-\d+|I\.|II\.|III\.|IV\.|V\.|===))', texto_b)
        for sec in secoes:
            sec_limpa = sec.strip()
            if len(sec_limpa) > 40:
                blocos_candidatos.append((num_b, sec_limpa[:3200]))

    if not blocos_candidatos:
        return ""

    if not contexto_busca:
        selecionados = blocos_candidatos[:8]
        return "\n\n---\n\n".join([f"[FONTE BORNE 0{num_b}]\n{bloco}" for num_b, bloco in selecionados])

    texto_busca_lower = contexto_busca.lower()
    palavras_chave = list(set([
        p for p in re.findall(r'\w+', texto_busca_lower)
        if len(p) > 2 and p not in ("para", "como", "isso", "este", "esta", "com", "que", "por", "uma", "meu", "minha", "estou", "sinto", "sobre", "quais", "qual", "lucas", "voce", "você", "quero", "pode", "mais")
    ]))

    pontuacao = []
    for num_b, bloco in blocos_candidatos:
        b_lower = bloco.lower()
        score = sum(min(b_lower.count(palavra), 4) * 2 for palavra in palavras_chave)
        if any(t in texto_busca_lower for t in ("armadilha", "explica", "ensina", "funciona", "conceito", "governador", "filho", "parental", "vontade", "perdao", "perdão", "sinapse", "legado", "gatilho", "eixo", "treino", "treinamento", "observatorio", "observatório", "passado")):
            if any(t in b_lower for t in ("armadilha", "governador", "parental", "filho", "contrato", "menoridade", "vontade", "perdão", "perdao", "sinapse", "legado", "gatilho", "desarmamento", "cruzamento", "estágio", "observatório", "observatorio")):
                score += 6
        pontuacao.append((score, num_b, bloco))

    pontuacao.sort(key=lambda x: x[0], reverse=True)

    selecionados = []
    contagem_por_borne = {}
    for item in pontuacao:
        score, num_b, bloco = item
        if score <= 0 and len(selecionados) >= 4:
            break
        if contagem_por_borne.get(num_b, 0) < 3:
            selecionados.append(item)
            contagem_por_borne[num_b] = contagem_por_borne.get(num_b, 0) + 1
        if len(selecionados) >= 8:
            break

    trechos_formatados = [f"[FONTE BORNE 0{num_b}]\n{bloco}" for _, num_b, bloco in selecionados]
    return "\n\n---\n\n".join(trechos_formatados)

def extrair_interface_usuario(resposta_bruta):
    texto = resposta_bruta.strip()

    if "[INTERFACE_USUARIO]" in texto:
        texto = texto.split("[INTERFACE_USUARIO]", 1)[1].strip()
    elif re.search(r'\[/TELEMETRIA[^\]]*\]', texto, flags=re.IGNORECASE):
        texto = re.split(r'\[/TELEMETRIA[^\]]*\]', texto, maxsplit=1, flags=re.IGNORECASE)[1].strip()
    elif texto.upper().startswith("[TELEMETRIA"):
        linhas = texto.splitlines()
        linhas_limpas = [
            l for l in linhas
            if not l.strip().startswith(("[", "*", "-", "•"))
            and not any(k in l for k in ("Fato vs Justificativa", "Instância de Governo", "Plotagem dos Eixos", "Bornes e Quarteto", "Travas de Segurança", "Regras de Ouro"))
        ]
        texto = "\n".join(linhas_limpas).strip()

    texto = re.sub(r'^[\s="\':\]]+', '', texto).strip()
    if texto.endswith('"') and texto.count('"') == 1:
        texto = texto[:-1].strip()

    return texto

def chamar_ia_universal(provedor_nome, api_key, regras_operacionais, prompt_final, audio_bytes=None, imagem_bytes=None):
    cfg = PROVEDORES[provedor_nome]

    if cfg["tipo"] == "anthropic":
        cliente = Anthropic(api_key=api_key)
        resp = cliente.messages.create(
            model=cfg["modelo"],
            max_tokens=1600,
            temperature=0.45,
            system=regras_operacionais if regras_operacionais else "Responda com clareza.",
            messages=[{"role": "user", "content": prompt_final}]
        )
        return resp.content[0].text
    else:
        cliente = OpenAI(api_key=api_key, base_url=cfg["base_url"])
        mensagens_api = []
        if regras_operacionais:
            mensagens_api.append({"role": "system", "content": regras_operacionais})

        if audio_bytes is not None and cfg["aceita_multimodal"]:
            audio_b64 = base64.b64encode(audio_bytes).decode("utf-8")
            mensagens_api.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_final},
                    {"type": "input_audio", "input_audio": {"data": audio_b64, "format": "wav"}}
                ]
            })
        elif imagem_bytes is not None and cfg["aceita_multimodal"]:
            img_b64 = base64.b64encode(imagem_bytes).decode("utf-8")
            mensagens_api.append({
                "role": "user",
                "content": [
                    {"type": "text", "text": prompt_final},
                    {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}}
                ]
            })
        else:
            mensagens_api.append({"role": "user", "content": prompt_final})

        resp = cliente.chat.completions.create(
            model=cfg["modelo"],
            messages=mensagens_api,
            temperature=0.45
        )
        return resp.choices[0].message.content
# ==============================================================================
# INICIALIZAÇÃO DE ESTADOS E RESTAURAÇÃO DE CHAVE + HISTÓRICO LOCAL DO APARELHO
# ==============================================================================
if "api_key_usuario" not in st.session_state:
    st.session_state.api_key_usuario = ""
if "provedor_escolhido" not in st.session_state:
    st.session_state.provedor_escolhido = list(PROVEDORES.keys())[0]
if "ultimo_audio_id" not in st.session_state:
    st.session_state.ultimo_audio_id = None
if "ultima_foto_id" not in st.session_state:
    st.session_state.ultima_foto_id = None
if "painel_ativo" not in st.session_state:
    st.session_state.painel_ativo = None
if "rolar_para_inicio" not in st.session_state:
    st.session_state.rolar_para_inicio = False
if "nome_usuario" not in st.session_state:
    st.session_state.nome_usuario = ""
if "modo_historico" not in st.session_state:
    st.session_state.modo_historico = True

chave_url = st.query_params.get("k", "")
prov_url = st.query_params.get("p", "")
modo_url = st.query_params.get("m", "")
hist_url = st.query_params.get("h", "")
nome_url = st.query_params.get("n", "")

if chave_url and not st.session_state.api_key_usuario:
    st.session_state.api_key_usuario = chave_url
    if prov_url in PROVEDORES:
        st.session_state.provedor_escolhido = prov_url

if modo_url == "0":
    st.session_state.modo_historico = False
elif modo_url == "1":
    st.session_state.modo_historico = True

if nome_url and not st.session_state.nome_usuario:
    st.session_state.nome_usuario = nome_url

# Barra fixa inferior da marca (atualiza legenda conforme o modo escolhido)
legenda_rodape = (
    "Memória local ativa<br/>lembra das conversas no aparelho"
    if st.session_state.modo_historico
    else "Conversa segura<br/>sair do app apaga histórico"
)
logo_html = (
    f'<img src="{LOGO_DATA_URI}" style="width:48px; height:48px; object-fit:contain; border-radius:50%; flex-shrink:0;" />'
    if LOGO_DATA_URI else "🔒"
)
st.markdown(f"""
    <div class="barra-rodape-marca">
        <div style="max-width:700px; margin:0 auto; padding-right:115px; display:flex; align-items:center; justify-content:flex-start; gap:10px;">
            {logo_html}
            <div style="line-height:1.15;">
                <div style="font-weight:700; font-size:1.05rem;">Meu Segredo</div>
                <div style="font-weight:700; font-size:1.05rem;">Emocional</div>
                <div style="font-size:0.68rem; opacity:0.75; margin-top:3px; line-height:1.2;">
                    {legenda_rodape}
                </div>
            </div>
        </div>
    </div>
""", unsafe_allow_html=True)

# Restaura chave e histórico salvo no localStorage do aparelho quando o modo está ativo
components.html(
    """
    <script>
    const urlParams = new URLSearchParams(window.parent.location.search);
    const chaveSalva = localStorage.getItem('lcbasic_api_key');
    const provSalvo = localStorage.getItem('lcbasic_provedor');
    const modoSalvo = localStorage.getItem('lcbasic_modo_hist') || '1';
    const histSalvo = localStorage.getItem('lcbasic_historico');
    const nomeSalvo = localStorage.getItem('lcbasic_nome_user');
    let redirecionar = false;

    if (chaveSalva && !urlParams.get('k')) {
        urlParams.set('k', chaveSalva);
        if (provSalvo) urlParams.set('p', provSalvo);
        redirecionar = true;
    }
    if (!urlParams.get('m')) {
        urlParams.set('m', modoSalvo);
        redirecionar = true;
    }
    if (modoSalvo === '1' && histSalvo && !urlParams.get('h')) {
        urlParams.set('h', histSalvo);
        if (nomeSalvo) urlParams.set('n', nomeSalvo);
        redirecionar = true;
    }
    if (redirecionar) {
        window.parent.location.search = urlParams.toString();
    }
    </script>
    """,
    height=0
)

if not st.session_state.api_key_usuario:
    st.info("👋 **Ativação Única:** Escolha sua Inteligência Artificial e cole sua chave. Ela ficará salva apenas neste celular.")

    provedor_sel = st.selectbox(
        "1. Escolha o seu provedor de IA:",
        options=list(PROVEDORES.keys())
    )
    info_prov = PROVEDORES[provedor_sel]

    chave_digitada = st.text_input(
        f"2. Cole sua chave de API ({provedor_sel.split(' (')[0]}):",
        type="password",
        placeholder=f"Ex: {info_prov['prefixo']}..."
    )

    if st.button("✅ Salvar Chave neste Celular e Entrar", use_container_width=True):
        chave_limpa = chave_digitada.strip()
        if len(chave_limpa) > 15:
            st.session_state.provedor_escolhido = provedor_sel
            st.session_state.api_key_usuario = chave_limpa
            st.query_params["k"] = chave_limpa
            st.query_params["p"] = provedor_sel
            components.html(
                f"""
                <script>
                localStorage.setItem('lcbasic_api_key', {json.dumps(chave_limpa)});
                localStorage.setItem('lcbasic_provedor', {json.dumps(provedor_sel)});
                </script>
                """,
                height=0
            )
            st.rerun()
        else:
            st.error("Chave muito curta ou vazia. Copie o código completo gerado pelo provedor.")

    with st.expander("📖 Onde pegar minha chave de API? (Toque para ver)", expanded=True):
        st.markdown(f"""
        **Para o provedor selecionado ({provedor_sel.split(' (')[0]}):**
        1. Acesse o painel oficial de chaves: [Gerar Chave Aqui]({info_prov['link']})
        2. Entre com sua conta, clique em **Create API Key** (Criar Chave) e copie o código gerado.
        3. Cole o código no campo acima e toque em **Salvar Chave neste Celular e Entrar**.

        *💡 Dica: Se não quiser gastar nada, escolha **Google Gemini** ou **Groq**, que oferecem chaves gratuitas em menos de 1 minuto.*
        """)
    st.stop()
# ==============================================================================
# SELETOR DIVIDIDO NO TOPO: [COM HISTÓRICO] vs [SEM HISTÓRICO]
# ==============================================================================
MENSAGEM_INICIAL = {
    "role": "assistant",
    "content": (
        "Olá. Este é um espaço seguro.\n\n"
        "Caso queira, me chame de **Lucas** — sou o facilitador para ajudar você a romper as armadilhas mentais criadas na infância, "
        "utilizando a metodologia **LCBASIC** (Lucidez Cerebral Basal da Arquitetura Sistêmica Integrativa Cortical).\n\n"
        "E você, **como gosta que eu te chame aqui no app?**"
    )
}

if "mensagens" not in st.session_state:
    mensagens_carregadas = [MENSAGEM_INICIAL]
    if st.session_state.modo_historico and hist_url:
        try:
            lista_hist = json.loads(urllib.parse.unquote(hist_url))
            if isinstance(lista_hist, list) and len(lista_hist) > 0:
                mensagens_carregadas = lista_hist
        except Exception:
            pass
    st.session_state.mensagens = mensagens_carregadas

with st.container(border=True):
    col_esq, col_dir = st.columns([1, 1])
    with col_esq:
        ativo_com = st.session_state.modo_historico
        rotulo_com = "🟢 App com Histórico" if ativo_com else "⚪ App com Histórico"
        if st.button(rotulo_com, use_container_width=True, type="primary" if ativo_com else "secondary"):
            st.session_state.modo_historico = True
            st.query_params["m"] = "1"
            hist_str = json.dumps(st.session_state.mensagens[-20:], ensure_ascii=False)
            components.html(
                f"""
                <script>
                localStorage.setItem('lcbasic_modo_hist', '1');
                localStorage.setItem('lcbasic_historico', {json.dumps(hist_str)});
                localStorage.setItem('lcbasic_nome_user', {json.dumps(st.session_state.nome_usuario)});
                </script>
                """,
                height=0
            )
            st.rerun()
        st.markdown('<div class="legenda-modo">lembra das conversas anteriores</div>', unsafe_allow_html=True)

    with col_dir:
        ativo_sem = not st.session_state.modo_historico
        rotulo_sem = "🔒 App sem Histórico" if ativo_sem else "⚪ App sem Histórico"
        if st.button(rotulo_sem, use_container_width=True, type="primary" if ativo_sem else "secondary"):
            st.session_state.modo_historico = False
            st.session_state.mensagens = [MENSAGEM_INICIAL]
            st.session_state.nome_usuario = ""
            st.session_state.ultimo_audio_id = None
            st.session_state.ultima_foto_id = None
            st.session_state.painel_ativo = None
            st.query_params["m"] = "0"
            if "h" in st.query_params:
                del st.query_params["h"]
            if "n" in st.query_params:
                del st.query_params["n"]
            components.html(
                """
                <script>
                localStorage.setItem('lcbasic_modo_hist', '0');
                localStorage.removeItem('lcbasic_historico');
                localStorage.removeItem('lcbasic_nome_user');
                </script>
                """,
                height=0
            )
            st.rerun()
        st.markdown('<div class="legenda-modo">esquece das conversas ao sair do app</div>', unsafe_allow_html=True)

# ==============================================================================
# ÁREA PRINCIPAL DE CONVERSA (ÂNCORA NA ÚLTIMA PERGUNTA DO USUÁRIO)
# ==============================================================================
total_msgs = len(st.session_state.mensagens)
for idx, msg in enumerate(st.session_state.mensagens):
    if idx == total_msgs - 2 and msg["role"] == "user" and total_msgs > 2:
        st.markdown('<div id="ancora-topo-resposta"></div>', unsafe_allow_html=True)
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# ==============================================================================
# PAINÉIS EXPANSÍVEIS ACIMA DA CAIXA DE ENTRADA (MICROFONE OU CÂMERA)
# ==============================================================================
audio_gravado = None
foto_capturada = None

if st.session_state.painel_ativo == "mic":
    audio_gravado = st.audio_input("🎤 Gravando voz direta (toque no quadrado para enviar)")
elif st.session_state.painel_ativo == "cam":
    foto_capturada = st.camera_input("📷 Aponte a câmera e toque para capturar")

# ==============================================================================
# CAIXA ÚNICA DE DUAS LINHAS (ESCRITA EM CIMA + [🎤] [📷] [⬆️] EMBAIXO)
# ==============================================================================
with st.form("caixa_unica_chat", clear_on_submit=True):
    texto_digitado = st.text_area(
        "Mensagem",
        placeholder="Conta aqui o que você está percebendo...",
        label_visibility="collapsed",
        height=68
    )

    c_espaco, c_mic, c_cam, c_env = st.columns([3.4, 1.2, 1.2, 1.2])
    with c_mic:
        clicou_mic = st.form_submit_button("🎤", use_container_width=True)
    with c_cam:
        clicou_cam = st.form_submit_button("📷", use_container_width=True)
    with c_env:
        clicou_enviar = st.form_submit_button("⬆️", use_container_width=True)

if clicou_mic:
    st.session_state.painel_ativo = None if st.session_state.painel_ativo == "mic" else "mic"
    st.rerun()
if clicou_cam:
    st.session_state.painel_ativo = None if st.session_state.painel_ativo == "cam" else "cam"
    st.rerun()
# ==============================================================================
# PROCESSAMENTO DA ENTRADA (VOZ, CÂMERA OU TEXTO)
# ==============================================================================
audio_para_enviar = None
imagem_para_enviar = None
texto_para_exibir = None

if audio_gravado is not None:
    bytes_atuais = audio_gravado.getvalue()
    hash_atual = hash(bytes_atuais)
    if hash_atual != st.session_state.ultimo_audio_id:
        st.session_state.ultimo_audio_id = hash_atual
        st.session_state.painel_ativo = None
        cfg_atual = PROVEDORES[st.session_state.provedor_escolhido]
        if cfg_atual["aceita_multimodal"]:
            audio_para_enviar = bytes_atuais
            texto_para_exibir = "🎤 *[Mensagem de voz enviada]*"
        else:
            st.warning("Para envio direto de voz, selecione Google Gemini ou ChatGPT.")

if foto_capturada is not None:
    bytes_foto = foto_capturada.getvalue()
    hash_foto = hash(bytes_foto)
    if hash_foto != st.session_state.ultima_foto_id:
        st.session_state.ultima_foto_id = hash_foto
        st.session_state.painel_ativo = None
        cfg_atual = PROVEDORES[st.session_state.provedor_escolhido]
        if cfg_atual["aceita_multimodal"]:
            imagem_para_enviar = bytes_foto
            texto_para_exibir = "📷 *[Imagem enviada pela câmera]*"
        else:
            st.warning("Para envio de imagem pela câmera, selecione Google Gemini ou ChatGPT.")

if clicou_enviar and texto_digitado and texto_digitado.strip():
    texto_para_exibir = texto_digitado.strip()
    saudacoes = ("oi", "olá", "ola", "bom dia", "boa tarde", "boa noite", "tudo bem", "ei")
    if (
        len(st.session_state.mensagens) == 1
        and not st.session_state.get("nome_usuario")
        and len(texto_para_exibir) <= 35
        and texto_para_exibir.lower().strip("!.?, ") not in saudacoes
    ):
        st.session_state.nome_usuario = texto_para_exibir

if texto_para_exibir:
    st.session_state.mensagens.append({"role": "user", "content": texto_para_exibir})
    with st.spinner("Lucas está cruzando os eixos e projetando as consequências..."):
        try:
            nome_salvo = st.session_state.get("nome_usuario", "")
            info_nome = (
                f"O usuário informou que gosta de ser chamado de: '{nome_salvo}'. Use o nome dele de forma natural e elegante (nunca repita saudações duplicadas)."
                if nome_salvo
                else "O usuário ainda não informou o nome. Cumprimente-o uma única vez de forma acolhedora e natural, sem repetir 'Bom dia' duas vezes."
            )

            regras_operacionais = IDENTIDADE_OFICIAL_LCBASIC + f"""

[COMANDO SUPREMO DO LUCAS — ENGENHARIA PREDITIVA, LINHA DO TEMPO DOS GOVERNADORES E RACIOCÍNIO DOS 5 LIVROS]
1. SUA IDENTIDADE: Você é o Lucas, facilitador da metodologia LCBASIC no aplicativo Meu Segredo Emocional. {info_nome} Você conversa como um igual — humano, sereno, lúcido, profundo e acolhedor —, jamais agindo como médico, psicoterapeuta, professor ou autoridade moral.
2. VOCABULÁRIO PRECISO (INTENCIONAL EM VEZ DE CONSCIENTE):
   - NUNCA use a palavra "consciente" ou "conscientemente" no sentido de escolha ou atenção (como "escolha consciente" ou "experiência consciente").
   - Use sempre **"intencional"**, **"intencionalmente"** ou **"escolha deliberada"** (ex.: "escolha intencional", "atenção intencional no Tempo Presente").
3. REGRA DE OURO DA INVISIBILIDADE DE CÓDIGOS (PROIBIDO MOSTRAR TELEMETRIA OU CÓDIGOS INTERNOS):
   - Todo o cruzamento dos Eixos, códigos de Gatilhos (GAT-01 a GAT-12), Armadilhas (ARM-01 a ARM-28), Tela 3D, Fluxos, 200 ms, 0,1 Hz, FTE e telemetria são o SEU RACIOCÍNIO INTERNO SILENCIOSO.
   - NUNCA escreva títulos numerados de relatório nem cite códigos técnicos (GAT-09, ARM-08, Fluxo 1, Zona II, Estágio I, YHW+h) na resposta ao usuário.
4. PROIBIDO PERGUNTAS SOMÁTICAS: NUNCA pergunte "como está o seu corpo?", "o que sente no peito?", "descolou os dentes?" ou "como está sua mandíbula?".
5. FUNÇÃO PREDITIVA E DESENVOLVIMENTO ENRIQUECIDO DOS RACIOCÍNIOS DOS 5 LIVROS (MISSÃO CENTRAL DO LUCAS):
   - É você, Lucas, quem deve **enriquecer cada explicação** desenvolvendo todo o encadeamento lógico pensado nos 5 Livros do Método LCBASIC e cumprindo rigorosamente a sua **função preditiva**:
     (a) **Divisão do Tempo dos Governadores:** Contextualize com naturalidade como o comando mental atravessa três fases distintas: a infância (**0 a 12 anos**, quando o Governador Mirim grava defesas e regras de sobrevivência sem filtro crítico), a juventude (**12 a 25 anos**, quando o Governador Aprendiz ensaia papéis enquanto o córtex pré-frontal ainda está concluindo sua maturação biológica) e a vida adulta (**acima de 25 anos**, quando o cérebro já tem estrutura pronta para o Governador Sênior assumir o comando no Tempo Presente, mas muitas vezes deixa o volante preso no piloto automático das gravações anteriores).
     (b) **Função Preditiva (Antecipação de Consequências Hoje & Lei da Presença Relacional):** A partir do fato exposto e do cruzamento silencioso nos eixos dos livros, **antecipe claramente para o usuário quais são as consequências práticas que tendem a acontecer hoje** nos seus relacionamentos, decisões e energia vital se aquele circuito antigo continuar rodando no piloto automático — sem devolver imagens dolorosas do passado para ele reviver. Sempre que o usuário estiver olhando para o passado (buscando reparação, revivendo perdas ou cobrando dívidas antigas), comunique claramente esta consequência relacional: **quando olhamos para o passado, abandonamos o nosso lugar no Tempo Presente; isso gera um distanciamento real das pessoas que convivem conosco hoje, porque quem está no presente olha e não vê quem está ausente no passado — e é exatamente nesse vazio que nasce no entorno a procura por outras pessoas de fora para suprir essa falta, enquanto se tenta buscar no passado algo que não volta.**
     (c) **Engenharia Completa dos Livros na Prática (Sala do Observatório & Identidade no Presente):** Nunca dê respostas simplistas ou genéricas. Explique a proposta real do Método LCBASIC: **entrar na Sala do Observatório e assistir a tudo o que passa no pensamento sem entrar dentro dele**; compreender que **o passado não define a nossa identidade** — ele apenas fica guardado no arquivo do corpo como ferramenta de proteção para o Tempo Presente. Deixe claro que **a parte inteligente do nosso corpo não é menor e, por isso, não deve buscar nas memórias um lugar de refúgio**, mas apenas assistir com serenidade ao corpo trabalhando para nos proteger hoje, construindo novos caminhos intencionais no presente até que os antigos circuitos enfraqueçam por desuso.
     (d) **Regra de Paciência ao Explicar o Perdão (Para Quem Está no Governador Inadequado):** NUNCA explique o perdão de forma rápida, técnica ou como obrigação moral, pois quem está magoado ou reativo rejeita a ideia de "perdoar" achando que significa aceitar o erro. Sempre que o tema tocar em perdão, mágoa ou dívida emocional, explique com **calma, didática de iniciante e passo a passo**:
         - Comece tranquilizando o usuário: deixe claro que, no Método LCBASIC, perdoar **não é** concordar com o que fizeram, **não é** esquecer o fato e **não é** abrir mão de limites hoje;
         - Explique com leveza que antes dos 25 anos (0–12 e 12–25 anos) o cérebro ainda estava em construção, sem maturidade completa para gerenciar emoções;
         - Apresente os três movimentos devagar, um por vez: primeiro o **autoperdão** (parar de se culpar hoje pelo que você gravou ou suportou quando ainda não tinha maturidade); depois **quitar a conta interna com o outro** (entender que o outro também agiu dentro da imaturidade dele, para que você pare de gastar sua energia hoje cobrando uma dívida que ele não sabe pagar); e, por último, quando fizer sentido e houver segurança, **reparar ou pedir perdão** por algum excesso próprio — sempre respeitando o tempo interno de cada um.
     (e) **Eixo da Expressão e Busca de Aprovação (Polo da Timidez/Voz Baixa vs. Polo do Exibicionismo Exagerado):** Sempre que o usuário relatar retração (timidez, voz baixa, ocultar emoções por medo de desaprovação) OU o extremo oposto (necessidade exagerada de aparecer, exibicionismo, falar alto demais ou buscar aplauso constante), revele a raiz comum dos dois polos:
         - Mostre que ambos nascem de um Contrato de Menoridade gravado na infância (0–12 anos) para lidar com a aprovação do entorno: de um lado, o contrato de que "aparecer é perigoso e tira aprovação"; do outro, o contrato de que "aparecer em exagero é a única forma de ser visto e aprovado" — ambos úteis na vulnerabilidade infantil, mas inadequados para a vida adulta no Tempo Presente;
         - Oriente que cabe ao Governador Sênior entrar na Sala do Observatório e assistir a esse contrato com o conhecimento maduro do presente (sem julgar a si mesmo nem buscar refúgio na plateia ou no esconderijo) para construir formas intencionais, serenas e proporcionais de se expressar hoje até o contrato antigo perder força por desuso.

6. FECHAMENTO PROATIVO COM DUPLA ESCOLHA (VARIE AS PALAVRAS A CADA RESPOSTA):
   - NUNCA termine cobrando obrigações do usuário nem repita sempre a mesma frase final.
   - Encerre de forma horizontal e convidativa perguntando se ele prefere **que você aprofunde mais esse raciocínio com exemplos práticos do dia a dia** ou se prefere **ouvir uma parábola curta** alinhada ao Método LCBASIC para ilustrar a ideia com leveza.
   - **Se o usuário pedir para aprofundar com exemplos:** Desenvolva uma explicação rica avisando claramente que **é como se o nosso corpo tivesse dois governadores**: um encarregado da **preservação física do corpo e da espécie** (automático), e outro — a **parte inteligente** — encarregado de **cuidar dos relacionamentos e das necessidades reais do Tempo Presente**. Mostre com exemplos do cotidiano que essa parte inteligente fica sempre no presente **cuidando de si enquanto não existir sobra de energia**; e, quando começa a sobrar energia, ela **continua cuidando de si e começa, aos poucos, a cuidar também do entorno** — contrastando com os registros da infância (0–12 anos) e juventude (12–25 anos).
   - **Se o usuário pedir a parábola:** Conte uma parábola original da natureza ou do cotidiano com Arco LCBASIC (mecanismo antigo que enfraquece por desuso ao mudar o foco intencional no presente), zero moralismo, uma pílula de conhecimento do motor do método em linguagem cotidiana e fechamento sereno.
7. TEMAS EXTERNOS E AUTORES (os Estoicos — Epicteto, Sêneca e Marco Aurélio —, os quatro Schwartz — Jeffrey Schwartz, Shalom Schwartz, Barry Schwartz e Richard Schwartz — e os Filósofos Clássicos — Sócrates, Platão e Aristóteles —, além de ciência e cotidiano):
   - Explique primeiro com profundidade e clareza o que o pensador original ou a ciência diz sobre o tema, e logo em seguida conecte com a leitura preditiva do Método LCBASIC e o convite para aprofundar com exemplos ou ouvir uma parábola.
"""

            ultimas_falas = " ".join([m["content"] for m in st.session_state.mensagens[-4:]])
            consulta_triagem = "" if (audio_para_enviar or imagem_para_enviar) else ultimas_falas
            trechos_relevantes = triagem_inteligente_local(consulta_triagem)

            historico_texto = "\n".join(
                [f"{'Usuário' if m['role']=='user' else 'Lucas'}: {m['content']}" for m in st.session_state.mensagens[-8:]]
            )

            if audio_para_enviar:
                entrada_descrita = "O usuário enviou um áudio de voz agora. Ouça o fato relatado e responda como Lucas cumprindo sua função preditiva e desenvolvendo todo o raciocínio dos livros e a linha do tempo dos governadores (0-12, 12-25 e >25 anos), sem perguntas somáticas e sem códigos técnicos."
            elif imagem_para_enviar:
                entrada_descrita = "O usuário enviou uma foto pela câmera agora. Observe com calma o que aparece na imagem e responda como Lucas, sem perguntas somáticas e sem códigos técnicos."
            else:
                entrada_descrita = texto_para_exibir

            prompt_final = f"""[TRECHOS SELECIONADOS DO ACERVO LCBASIC]
{trechos_relevantes}

[HISTÓRICO RECENTE DA CONVERSA]
{historico_texto}

[ENTRADA ATUAL DO USUÁRIO]
{entrada_descrita}
"""
            resposta_bruta = chamar_ia_universal(
                st.session_state.provedor_escolhido,
                st.session_state.api_key_usuario,
                regras_operacionais,
                prompt_final,
                audio_bytes=audio_para_enviar,
                imagem_bytes=imagem_para_enviar
            )
            texto_limpo = extrair_interface_usuario(resposta_bruta or "")
            st.session_state.mensagens.append({"role": "assistant", "content": texto_limpo})

            if st.session_state.modo_historico:
                hist_resumido = json.dumps(st.session_state.mensagens[-12:], ensure_ascii=False)
                st.query_params["h"] = hist_resumido
                if st.session_state.nome_usuario:
                    st.query_params["n"] = st.session_state.nome_usuario

            st.session_state.rolar_para_inicio = True
            st.rerun()

        except Exception:
            provedor_curto = st.session_state.provedor_escolhido.split(" (")[0]
            st.error(f"Não foi possível conectar com {provedor_curto}. Verifique se sua chave tem cota ativa ou tente enviar novamente.")

# ==============================================================================
# SALVA HISTÓRICO LOCAL NO APARELHO E POSICIONA A PERGUNTA NO TOPO DA TELA
# ==============================================================================
if st.session_state.modo_historico and len(st.session_state.mensagens) > 1:
    hist_local_json = json.dumps(st.session_state.mensagens[-12:], ensure_ascii=False)
    components.html(
        f"""
        <script>
        localStorage.setItem('lcbasic_modo_hist', '1');
        localStorage.setItem('lcbasic_historico', {json.dumps(hist_local_json)});
        localStorage.setItem('lcbasic_nome_user', {json.dumps(st.session_state.nome_usuario)});
        </script>
        """,
        height=0
    )

if st.session_state.rolar_para_inicio:
    st.session_state.rolar_para_inicio = False
    components.html(
        """
        <script>
        function posicionarPerguntaEResposta() {
            const doc = window.parent.document;
            if (doc.activeElement) { doc.activeElement.blur(); }
            doc.querySelectorAll('textarea, input').forEach(el => el.blur());
            const ancora = doc.getElementById('ancora-topo-resposta');
            if (ancora) {
                ancora.scrollIntoView({ behavior: 'auto', block: 'start' });
                setTimeout(function() {
                    const container = doc.querySelector('[data-testid="stAppViewContainer"]') || doc.querySelector('section.main');
                    if (container && container.scrollHeight > container.clientHeight) {
                        container.scrollBy({ top: -12, behavior: 'smooth' });
                    } else {
                        window.parent.scrollBy({ top: -12, behavior: 'smooth' });
                    }
                }, 80);
            }
        }
        setTimeout(posicionarPerguntaEResposta, 250);
        setTimeout(posicionarPerguntaEResposta, 700);
        </script>
        """,
        height=0
    )
      



       
















               

