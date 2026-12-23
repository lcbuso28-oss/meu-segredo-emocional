


import os
import re
import json
import base64
import streamlit as st
import streamlit.components.v1 as components
from openai import OpenAI
from anthropic import Anthropic

# ==============================================================================
# CONFIGURAÇÕES VISUAIS DO APP NO CELULAR (LOGO NO TOPO + CAIXA ÚNICA)
# ==============================================================================
st.set_page_config(
    page_title="Meu Segredo Emocional",
    page_icon="🔒",
    layout="centered",
    initial_sidebar_state="collapsed"
)

st.markdown("""
    <style>
    #MainMenu, footer, header, .stDeployButton, div[data-testid="stToolbar"] {
        visibility: hidden !important;
        display: none !important;
    }

    /* Esconde qualquer selo residual do Streamlit caso carregue antes do embed */
    div[class*="viewerBadge"], a[class*="viewerBadge"], div[data-testid="stStatusWidget"],
    div[class*="_container_"][class*="_gzau3_"], div[class*="profileContainer"] {
        display: none !important;
        visibility: hidden !important;
        opacity: 0 !important;
        pointer-events: none !important;
    }

    /* Esconde a dica "Press Ctrl+Enter to submit form" */
    div[data-testid="InputInstructions"] {
        display: none !important;
    }

    .block-container {
        padding-top: 0.4rem !important;
        padding-bottom: 1.5rem !important;
    }

    /* Barra superior presa no alto da tela ao rolar a conversa */
    .topo-fixo-app {
        position: sticky;
        top: 0;
        z-index: 999;
        background-color: var(--background-color);
        padding: 0.45rem 0 0.35rem 0;
        border-bottom: 1px solid rgba(128, 128, 128, 0.15);
        margin-bottom: 0.4rem;
    }

    /* Mantém todos os botões horizontais lado a lado no celular sem empilhar */
    div[data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 0.25rem !important;
        align-items: center !important;
    }
    div[data-testid="stHorizontalBlock"] > div {
        min-width: 0 !important;
    }

    /* Caixa de ferramentas compacta no alto (texto inteiro sem cortar) */
    div[data-testid="stVerticalBlockBorderWrapper"] {
        border-radius: 14px !important;
        padding: 0.25rem 0.3rem !important;
        margin-bottom: 0.5rem !important;
    }
    div[data-testid="stVerticalBlockBorderWrapper"] button {
        border-radius: 999px !important;
        height: 2rem !important;
        min-height: 2rem !important;
        padding: 0 0.1rem !important;
        font-size: 0.72rem !important;
        white-space: nowrap !important;
        overflow: visible !important;
    }

    /* Caixa única de entrada no rodapé */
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

PASTA_APP = os.path.dirname(os.path.abspath(__file__))
ARQUIVO_BIBLIOTECA = os.path.join(PASTA_APP, "biblioteca_8_bornes_lcbasic_v8.json")
ARQUIVO_LOGO = os.path.join(PASTA_APP, "logo_app.png")

@st.cache_data
def carregar_logo_b64():
    if os.path.exists(ARQUIVO_LOGO):
        with open(ARQUIVO_LOGO, "rb") as f:
            return "data:image/png;base64," + base64.b64encode(f.read()).decode("utf-8")
    return ""

LOGO_DATA_URI = carregar_logo_b64()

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
# CARREGAMENTO AUTOMÁTICO DOS 8 BORNES (.JSON)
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
def triagem_inteligente_local(pergunta_usuario):
    blocos_candidatos = []
    for num_b in (1, 2, 5, 6, 7):
        texto_b = conteudo_bornes.get(str(num_b), "").strip()
        if not texto_b:
            continue
        secoes = re.split(r'(?=\n(?:CAP[ÍI]TULO|LIVRO|SE[ÇC][ÃA]O|I\.|II\.|III\.|IV\.|V\.|===))', texto_b)
        for sec in secoes:
            sec_limpa = sec.strip()
            if len(sec_limpa) > 40:
                blocos_candidatos.append((num_b, sec_limpa[:2200]))

    if not blocos_candidatos:
        return ""

    if not pergunta_usuario:
        selecionados = blocos_candidatos[:3]
        return "\n\n---\n\n".join([f"[FONTE BORNE 0{num_b}]\n{bloco}" for num_b, bloco in selecionados])

    palavras_chave = [
        p for p in re.findall(r'\w+', pergunta_usuario.lower())
        if len(p) > 3 and p not in ("para", "como", "isso", "este", "esta", "com", "que", "por", "uma", "meu", "minha", "estou", "sinto")
    ]

    pontuacao = []
    for num_b, bloco in blocos_candidatos:
        b_lower = bloco.lower()
        score = sum(b_lower.count(palavra) for palavra in palavras_chave)
        pontuacao.append((score, num_b, bloco))

    pontuacao.sort(key=lambda x: x[0], reverse=True)
    selecionados = [item for item in pontuacao[:4] if item[0] > 0]
    if not selecionados:
        selecionados = pontuacao[:2]

    trechos_formatados = [f"[FONTE BORNE 0{num_b}]\n{bloco}" for _, num_b, bloco in selecionados]
    return "\n\n---\n\n".join(trechos_formatados)

def extrair_interface_usuario(resposta_bruta):
    if "[INTERFACE_USUARIO]" in resposta_bruta:
        return resposta_bruta.split("[INTERFACE_USUARIO]", 1)[1].strip()
    return resposta_bruta.strip()

def chamar_ia_universal(provedor_nome, api_key, regras_operacionais, prompt_final, audio_bytes=None, imagem_bytes=None):
    cfg = PROVEDORES[provedor_nome]

    if cfg["tipo"] == "anthropic":
        cliente = Anthropic(api_key=api_key)
        resp = cliente.messages.create(
            model=cfg["modelo"],
            max_tokens=1200,
            temperature=0.35,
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
            temperature=0.35
        )
        return resp.choices[0].message.content

# ==============================================================================
# BARRA SUPERIOR FIXA NO ALTO (LOGOTIPO NO LUGAR DO CADEADO + TÍTULO PRESO)
# ==============================================================================
logo_html = (
    f'<img src="{LOGO_DATA_URI}" style="width:46px; height:46px; object-fit:contain; border-radius:50%; flex-shrink:0;" />'
    if LOGO_DATA_URI else "🔒"
)
st.markdown(f"""
    <div class="topo-fixo-app">
        <div style="display:flex; align-items:center; justify-content:flex-start; gap:12px;">
            {logo_html}
            <div>
                <h2 style="margin:0; padding:0; font-size:1.35rem; line-height:1.15;">Meu Segredo Emocional</h2>
                <p style="margin:0.15rem 0 0 0; font-size:0.78rem; opacity:0.75;">Conversa segura - sair do app apaga histórico</p>
            </div>
        </div>
    </div>
""", unsafe_allow_html=True)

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

chave_url = st.query_params.get("k", "")
prov_url = st.query_params.get("p", "")

if chave_url and not st.session_state.api_key_usuario:
    st.session_state.api_key_usuario = chave_url
    if prov_url in PROVEDORES:
        st.session_state.provedor_escolhido = prov_url

# Ativa automaticamente ?embed=true (remove coroa e bonequinho) + restaura chave salva
components.html(
    """
    <script>
    const urlParams = new URLSearchParams(window.parent.location.search);
    const chaveSalva = localStorage.getItem('lcbasic_api_key');
    const provSalvo = localStorage.getItem('lcbasic_provedor');
    let precisaRedirecionar = false;

    if (urlParams.get('embed') !== 'true') {
        urlParams.set('embed', 'true');
        precisaRedirecionar = true;
    }
    if (chaveSalva && !urlParams.get('k')) {
        urlParams.set('k', chaveSalva);
        if (provSalvo) urlParams.set('p', provSalvo);
        precisaRedirecionar = true;
    }
    if (precisaRedirecionar) {
        window.parent.location.search = urlParams.toString();
    }
    </script>
    """,
    height=0
)

if not st.session_state.api_key_usuario:
    st.info("👋 **Ativação Única:** Escolha sua Inteligência Artificial e cole sua chave. Ela ficará salva apenas neste celular; suas conversas continuam sendo apagadas ao sair.")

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
            st.query_params["embed"] = "true"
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
# CAIXA ÚNICA DE FERRAMENTAS NO ALTO DO CHAT (TEXTO COMPLETO SEM CORTAR)
# ==============================================================================
MENSAGEM_INICIAL = {
    "role": "assistant",
    "content": "Olá. Este é um espaço seguro: sair do app apaga todo o histórico. Escreva abaixo ou use o **🎤 microfone** e a **📷 câmera**."
}

if "mensagens" not in st.session_state:
    st.session_state.mensagens = [MENSAGEM_INICIAL]

with st.container(border=True):
    f1, f2, f3 = st.columns([1.05, 1, 0.95])
    with f1:
        if st.button("🆘 Esfriar", use_container_width=True, help="Pausa física imediata"):
            roteiro_calma = (
                "**Pare por 30 segundos antes de decidir ou responder qualquer coisa:**\n\n"
                "1. **Solte os dentes:** Desencoste os dentes de cima dos de baixo e repouse a língua suavemente no céu da boca.\n"
                "2. **Apoie os pés:** Sinta as duas solas dos pés firmes no chão horizontal.\n"
                "3. **Abra o olhar:** Suavize os olhos e enxergue o ambiente inteiro ao seu redor na luz presente.\n"
                "4. **Dois Suspiros Duplos:** Puxe o ar pelo nariz, dê mais uma puxada curta sem soltar, e sopre bem devagar pela boca. Repita mais uma vez.\n\n"
                "Quando o peito baixar um pouco, me diga o que mudou aí no corpo."
            )
            st.session_state.mensagens.append({"role": "assistant", "content": roteiro_calma})
            st.session_state.painel_ativo = None
            st.session_state.rolar_para_inicio = True
            st.rerun()
    with f2:
        if st.button("🗑️ Limpar", use_container_width=True, help="Apagar conversa agora"):
            st.session_state.mensagens = [MENSAGEM_INICIAL]
            st.session_state.ultimo_audio_id = None
            st.session_state.ultima_foto_id = None
            st.session_state.painel_ativo = None
            st.rerun()
    with f3:
        if st.button("🔑 Chave", use_container_width=True, help="Trocar Chave de API"):
            st.session_state.api_key_usuario = ""
            st.session_state.painel_ativo = None
            st.query_params.clear()
            st.query_params["embed"] = "true"
            components.html(
                """
                <script>
                localStorage.removeItem('lcbasic_api_key');
                localStorage.removeItem('lcbasic_provedor');
                const urlLimpa = window.parent.location.origin + window.parent.location.pathname + '?embed=true';
                window.parent.history.replaceState({}, document.title, urlLimpa);
                </script>
                """,
                height=0
            )
            st.rerun()

# ==============================================================================
# ÁREA PRINCIPAL DE CONVERSA (COM ÂNCORA REAL NO INÍCIO DA ÚLTIMA RESPOSTA)
# ==============================================================================
total_msgs = len(st.session_state.mensagens)
for idx, msg in enumerate(st.session_state.mensagens):
    if idx == total_msgs - 1 and msg["role"] == "assistant" and total_msgs > 1:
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

if texto_para_exibir:
    st.session_state.mensagens.append({"role": "user", "content": texto_para_exibir})
    with st.spinner("Observando com calma..."):
        try:
            regras_operacionais = conteudo_bornes.get("3", "").strip()
            if conteudo_bornes.get("4", "").strip():
                regras_operacionais += "\n\n[DIRETRIZES COMPLEMENTARES]\n" + conteudo_bornes["4"].strip()

            consulta_triagem = "" if (audio_para_enviar or imagem_para_enviar) else texto_para_exibir
            trechos_relevantes = triagem_inteligente_local(consulta_triagem)

            historico_texto = "\n".join(
                [f"{'Usuário' if m['role']=='user' else 'Orientador'}: {m['content']}" for m in st.session_state.mensagens[-6:]]
            )

            if audio_para_enviar:
                entrada_descrita = "O usuário enviou um áudio de voz agora. Ouça com atenção o que ele falou e responda seguindo rigorosamente as regras operacionais."
            elif imagem_para_enviar:
                entrada_descrita = "O usuário enviou uma foto pela câmera agora. Observe com calma o que aparece na imagem e responda seguindo rigorosamente as regras operacionais."
            else:
                entrada_descrita = texto_para_exibir

            prompt_final = f"""[TRECHOS SELECIONADOS DO ACERVO]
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
            st.session_state.rolar_para_inicio = True
            st.rerun()

        except Exception:
            provedor_curto = st.session_state.provedor_escolhido.split(" (")[0]
            st.error(f"Não foi possível conectar com {provedor_curto}. Verifique se sua chave tem cota ativa ou tente enviar novamente.")

# ==============================================================================
# ROLA PARA O INÍCIO DA RESPOSTA E FECHA O TECLADO APÓS RENDERIZAR A TELA
# ==============================================================================
if st.session_state.rolar_para_inicio:
    st.session_state.rolar_para_inicio = False
    components.html(
        """
        <script>
        setTimeout(function() {
            const doc = window.parent.document;
            if (doc.activeElement) { doc.activeElement.blur(); }
            doc.querySelectorAll('textarea, input').forEach(el => el.blur());
            const ancora = doc.getElementById('ancora-topo-resposta');
            const container = doc.querySelector('[data-testid="stAppViewContainer"]') || doc.querySelector('section.main');
            if (ancora && container) {
                const posTop = ancora.getBoundingClientRect().top + container.scrollTop - 85;
                container.scrollTo({ top: Math.max(0, posTop), behavior: 'smooth' });
            } else if (ancora) {
                ancora.scrollIntoView({ behavior: 'smooth', block: 'start' });
            }
        }, 350);
        </script>
        """,
        height=0
    )
            
















               

