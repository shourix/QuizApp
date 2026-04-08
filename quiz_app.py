import streamlit as st
import os
import json
import random
import re
from pathlib import Path

# --- ライブラリ ---
try:
    from langchain_text_splitters import RecursiveCharacterTextSplitter
except ImportError:
    from langchain.text_splitter import RecursiveCharacterTextSplitter

from langchain_community.document_loaders import Docx2txtLoader
from langchain_core.documents import Document
# from google import genai  # Gemini一時無効化
import anthropic
import PyPDF2
from dotenv import load_dotenv

# --- 設定 ---
DATA_FOLDER = "./data"
# GEMINI_MODEL = "gemini-2.5-flash"  # Gemini一時無効化
ANTHROPIC_MODEL = "claude-haiku-4-5"

# --- .env.local からAPIキー読み込み ---
load_dotenv(".env.local")
# GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")  # Gemini一時無効化
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# --- 画面設定 ---
st.set_page_config(
    page_title="手順書クイズ",
    page_icon="📋",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- カスタムCSS ---
st.markdown("""
<style>
    html, body, [class*="css"] {
        font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Noto Sans JP", sans-serif;
    }

    .stApp {
        background: #F9F9F8;
        color: #1A1A1A;
    }

    section[data-testid="stSidebar"] {
        background: #F5F5F4;
    }

    .main-title {
        font-size: 1.5rem;
        font-weight: 600;
        color: #1A1A1A;
        margin-bottom: 0.1rem;
    }

    .sub-title {
        color: #6B7280;
        font-size: 0.85rem;
        margin-bottom: 2rem;
    }

    .question-card {
        background: #FFFFFF;
        border: 1px solid #E5E5E5;
        border-left: 3px solid #D97706;
        border-radius: 8px;
        padding: 1.5rem;
        margin: 1rem 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.08);
    }

    .question-number {
        color: #D97706;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        margin-bottom: 0.5rem;
    }

    .question-text {
        font-size: 1.05rem;
        font-weight: 500;
        color: #1A1A1A;
        line-height: 1.7;
    }

    .answer-correct {
        background: #F0FDF4;
        border: 1px solid #BBF7D0;
        border-radius: 6px;
        padding: 0.8rem 1rem;
        color: #166534;
        margin: 0.4rem 0;
    }

    .answer-wrong {
        background: #FEF2F2;
        border: 1px solid #FECACA;
        border-radius: 6px;
        padding: 0.8rem 1rem;
        color: #991B1B;
        margin: 0.4rem 0;
    }

    .answer-neutral {
        background: #F9F9F9;
        border: 1px solid #E5E5E5;
        border-radius: 6px;
        padding: 0.8rem 1rem;
        color: #374151;
        margin: 0.4rem 0;
    }

    .score-display {
        font-size: 2.5rem;
        font-weight: 700;
        color: #1A1A1A;
        text-align: center;
    }

    .score-label {
        text-align: center;
        color: #6B7280;
        font-size: 0.85rem;
    }

    .explanation-box {
        background: #FFFBEB;
        border: 1px solid #FDE68A;
        border-radius: 6px;
        padding: 1rem;
        margin-top: 0.8rem;
        color: #92400E;
        font-size: 0.9rem;
        line-height: 1.6;
    }

    .stButton > button {
        background: #FFFFFF;
        border: 1px solid #D1D5DB;
        color: #374151;
        font-size: 0.85rem;
        transition: all 0.15s;
    }

    .stButton > button:hover {
        background: #F3F4F6;
        border-color: #9CA3AF;
        color: #1A1A1A;
    }

    div[data-testid="stRadio"] label {
        color: #1A1A1A !important;
    }

    div[data-testid="stRadio"] label:hover {
        background: #F3F4F6;
        border-radius: 4px;
    }

    .stProgress > div > div {
        background: #D97706;
    }
</style>
""", unsafe_allow_html=True)

# --- 関数群 ---

def load_documents(selected_files: list = None):
    """dataフォルダからdocx/pdfを読み込む。selected_filesが指定されてればそれのみ読み込む"""
    if not os.path.exists(DATA_FOLDER):
        os.makedirs(DATA_FOLDER)
        return []

    documents = []

    if selected_files:
        files_to_load = selected_files
    else:
        files_to_load = [f for f in os.listdir(DATA_FOLDER) if f.endswith(('.docx', '.pdf'))]

    for file in files_to_load:
        file_path = os.path.join(DATA_FOLDER, file)
        try:
            if file.endswith('.docx'):
                loader = Docx2txtLoader(file_path)
                docs = loader.load()
                documents.extend(docs)

            elif file.endswith('.pdf'):
                try:
                    with open(file_path, 'rb') as pdf_file:
                        pdf_reader = PyPDF2.PdfReader(pdf_file)
                        pdf_text = ""
                        for page_num in range(len(pdf_reader.pages)):
                            page = pdf_reader.pages[page_num]
                            pdf_text += page.extract_text()

                        doc = Document(page_content=pdf_text, metadata={"source": file})
                        documents.append(doc)
                except Exception as pdf_error:
                    st.error(f"PDF読み込みエラー: {file} - {pdf_error}")

        except Exception as e:
            st.error(f"読み込みエラー: {file} - {e}")

    return documents


def get_document_text(selected_files: list = None):
    """全ドキュメントのテキストを結合して返す"""
    docs = load_documents(selected_files)
    if not docs:
        return ""

    # テキスト分割
    splitter = RecursiveCharacterTextSplitter(chunk_size=2000, chunk_overlap=200)
    splits = splitter.split_documents(docs)

    # 全テキストを結合（上限あり）
    full_text = "\n\n".join([d.page_content for d in splits])
    # Claudeの200Kトークン対応。最大200,000文字
    return full_text[:200000]


def _parse_quiz_json(text: str) -> list:
    """API応答テキストからJSONをパースする"""
    text = text.strip()
    text = re.sub(r'```json\s*', '', text)
    text = re.sub(r'```\s*', '', text)
    text = text.strip()
    return json.loads(text)


def _build_prompt(doc_text: str, num_questions: int, question_type: str) -> str:
    """問題生成用プロンプトを構築する"""
    if question_type == "4択問題":
        type_instruction = """各問題は以下のJSON形式で出力してください:
{"type": "multiple_choice", "question": "問題文", "choices": ["A. 選択肢1", "B. 選択肢2", "C. 選択肢3", "D. 選択肢4"], "correct": "A", "explanation": "解説文"}"""
    elif question_type == "○×問題":
        type_instruction = """各問題は以下のJSON形式で出力してください:
{"type": "true_false", "question": "問題文（正しいか間違っているかを判断する文章）", "choices": ["○ 正しい", "× 間違い"], "correct": "○", "explanation": "解説文"}"""
    else:
        type_instruction = """各問題は以下のJSON形式で出力してください:
{"type": "fill_blank", "question": "問題文（重要な数値を【　　】で空欄にした文章）", "choices": ["A. 選択肢1", "B. 選択肢2", "C. 選択肢3", "D. 選択肢4"], "correct": "A", "explanation": "解説文"}"""

    return f"""以下の手順書・仕様書のテキストを読んで、理解度確認のための問題を{num_questions}問作成してください。

【手順書テキスト】
{doc_text}

【問題作成の指示】
- 手順書に書かれている具体的な数値、手順、名称などを問う問題を作成してください
- 表に書かれた仕様値（電圧範囲、電流範囲など）も積極的に出題してください
- 操作手順（何番目に何をするか）も出題してください
- 紛らわしい選択肢を入れて、しっかり理解していないと間違えるような問題にしてください

{type_instruction}

全{num_questions}問をJSON配列として出力してください。JSONのみ出力し、余分な説明は不要です。
出力形式: [{{"type": "...", "question": "...", ...}}, ...]"""


def generate_quiz(doc_text: str, num_questions: int, question_type: str) -> tuple[list, str]:
    """Gemini APIで問題生成を試み、失敗したらClaude APIにフォールバックする。
    Returns: (questions, used_api) where used_api is "gemini" or "claude"
    """
    prompt = _build_prompt(doc_text, num_questions, question_type)

    # # 1. Gemini APIを試行（一時無効化）
    # if GEMINI_API_KEY:
    #     try:
    #         client = genai.Client(api_key=GEMINI_API_KEY)
    #         response = client.models.generate_content(
    #             model=GEMINI_MODEL,
    #             contents=prompt
    #         )
    #         text = response.text
    #         return _parse_quiz_json(text), "gemini"
    #     except Exception:
    #         pass  # Claudeにフォールバック

    # 2. Claude API
    if ANTHROPIC_API_KEY:
        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        message = client.messages.create(
            model=ANTHROPIC_MODEL,
            max_tokens=8192,
            messages=[{"role": "user", "content": prompt}]
        )
        text = message.content[0].text
        return _parse_quiz_json(text), "claude"

    raise RuntimeError(".env.local に ANTHROPIC_API_KEY を設定してください。")



# --- セッション状態の初期化 ---
def init_session():
    defaults = {
        "questions": [],
        "current_q": 0,
        "answers": {},
        "quiz_started": False,
        "quiz_finished": False,
        "generating": False,
        "selected_files": [],
    }
    for k, v in defaults.items():
        if k not in st.session_state:
            st.session_state[k] = v


init_session()

# --- サイドバー ---
with st.sidebar:
    st.markdown("### 📁 手順書ファイル")

    # ファイルアップロード
    uploaded = st.file_uploader(
        "手順書をアップロード",
        type=["docx", "pdf"],
        accept_multiple_files=True,
        help="docx または PDF形式"
    )

    if uploaded:
        if not os.path.exists(DATA_FOLDER):
            os.makedirs(DATA_FOLDER)
        for f in uploaded:
            save_path = os.path.join(DATA_FOLDER, f.name)
            with open(save_path, "wb") as fp:
                fp.write(f.getbuffer())
        st.success(f"{len(uploaded)}件 保存完了")

    # 読み込み済みファイル一覧と選択
    if os.path.exists(DATA_FOLDER):
        available_files = [f for f in os.listdir(DATA_FOLDER) if f.endswith(('.docx', '.pdf'))]
        if available_files:
            st.markdown("**読み込むファイルを選択:**")
            st.session_state.selected_files = st.multiselect(
                "ファイルを選択（複数選択可）",
                available_files,
                default=available_files,
                label_visibility="collapsed"
            )

            if st.session_state.selected_files:
                st.caption(f"✅ {len(st.session_state.selected_files)}個のファイルを読み込みます")
            else:
                st.warning("⚠️ ファイルを選択してください")
        else:
            st.info("📤 ファイルをアップロードしてください")

    st.divider()

    st.markdown("### 🎯 クイズ設定")
    num_q = st.slider("問題数", 3, 15, 5)
    q_type = st.selectbox("問題形式", ["4択問題", "○×問題", "穴埋め問題"])

    generate_btn = st.button("🚀 問題を生成する", use_container_width=True)


# --- メインエリア ---
st.markdown('<div class="main-title">📋 手順書クイズシステム</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">手順書から自動生成される理解度確認テスト</div>', unsafe_allow_html=True)

# --- 問題生成 ---
if generate_btn:
    if not ANTHROPIC_API_KEY:  # Gemini一時無効化のためClaude APIキーのみチェック
        st.error("⚠️ .env.local に ANTHROPIC_API_KEY を設定してください。")
    elif not os.path.exists(DATA_FOLDER) or not [f for f in os.listdir(DATA_FOLDER) if f.endswith(('.docx', '.pdf'))]:
        st.error("⚠️ サイドバーから手順書ファイルをアップロードしてください")
    elif not st.session_state.selected_files:
        st.error("⚠️ サイドバーから読み込むファイルを選択してください")
    else:
        with st.spinner("🤖 AIが問題を生成中..."):
            try:
                doc_text = get_document_text(st.session_state.selected_files)
                if not doc_text:
                    st.error("ドキュメントからテキストを読み込めませんでした")
                else:
                    questions, used_api = generate_quiz(
                        doc_text, num_q, q_type
                    )
                    st.session_state.questions = questions
                    st.session_state.current_q = 0
                    st.session_state.answers = {}
                    st.session_state.quiz_started = True
                    st.session_state.quiz_finished = False
                    if used_api == "gemini":
                        st.session_state.api_message = "✅ Gemini API を使用しました"
                    else:
                        st.session_state.api_message = "⚠️ Gemini の無料枠が終了したため Claude API を使用しました"
                    st.rerun()
            except json.JSONDecodeError as e:
                st.error(f"問題の解析に失敗しました。もう一度試してください。({e})")
            except Exception as e:
                st.error(f"エラーが発生しました: {e}")


# --- クイズ表示 ---
if st.session_state.quiz_started and st.session_state.questions:
    if st.session_state.get("api_message"):
        st.caption(st.session_state.api_message)

    questions = st.session_state.questions
    total = len(questions)

    if not st.session_state.quiz_finished:
        current = st.session_state.current_q
        
        # プログレスバー
        progress = current / total
        st.progress(progress)
        st.caption(f"問題 {current + 1} / {total}")
        
        q = questions[current]
        
        # 問題カード
        st.markdown(f"""
        <div class="question-card">
            <div class="question-number">Q{current + 1} &nbsp;·&nbsp; {q.get('type', '').replace('multiple_choice','4択').replace('true_false','○×').replace('fill_blank','穴埋め')}</div>
            <div class="question-text">{q['question']}</div>
        </div>
        """, unsafe_allow_html=True)
        
        # 選択肢
        choices = q.get("choices", [])
        already_answered = current in st.session_state.answers
        
        if not already_answered:
            selected = st.radio(
                "回答を選んでください",
                choices,
                key=f"q_{current}",
                label_visibility="collapsed"
            )
            
            col1, col2, col3 = st.columns([2, 1, 2])
            with col2:
                if st.button("✅ 回答する", use_container_width=True):
                    st.session_state.answers[current] = selected
                    st.rerun()
        
        else:
            user_answer = st.session_state.answers[current]
            correct_key = q.get("correct", "")
            
            for choice in choices:
                is_correct_choice = choice.startswith(correct_key)
                is_user_choice = (choice == user_answer)
                
                if is_correct_choice and is_user_choice:
                    st.markdown(f'<div class="answer-correct">✅ {choice}（あなたの回答・正解）</div>', unsafe_allow_html=True)
                elif is_correct_choice:
                    st.markdown(f'<div class="answer-correct">✅ {choice}（正解）</div>', unsafe_allow_html=True)
                elif is_user_choice:
                    st.markdown(f'<div class="answer-wrong">❌ {choice}（あなたの回答）</div>', unsafe_allow_html=True)
                else:
                    st.markdown(f'<div class="answer-neutral">{choice}</div>', unsafe_allow_html=True)
            
            # 解説
            if "explanation" in q:
                st.markdown(f'<div class="explanation-box">💡 <strong>解説：</strong>{q["explanation"]}</div>', unsafe_allow_html=True)
            
            # 次へボタン
            st.markdown("")
            col1, col2, col3 = st.columns([2, 1, 2])
            with col2:
                if current < total - 1:
                    if st.button("次の問題 →", use_container_width=True):
                        st.session_state.current_q += 1
                        st.rerun()
                else:
                    if st.button("📊 結果を見る", use_container_width=True):
                        st.session_state.quiz_finished = True
                        st.rerun()
    
    else:
        # --- 結果画面 ---
        st.markdown("## 🏆 クイズ結果")
        
        correct_count = 0
        for i, q in enumerate(questions):
            if i in st.session_state.answers:
                user_ans = st.session_state.answers[i]
                correct_key = q.get("correct", "")
                if user_ans.startswith(correct_key):
                    correct_count += 1
        
        score_pct = int(correct_count / total * 100)
        
        # スコア表示
        col1, col2, col3 = st.columns(3)
        with col1:
            st.markdown(f'<div class="score-display">{correct_count}/{total}</div>', unsafe_allow_html=True)
            st.markdown('<div class="score-label">正解数</div>', unsafe_allow_html=True)
        with col2:
            st.markdown(f'<div class="score-display">{score_pct}%</div>', unsafe_allow_html=True)
            st.markdown('<div class="score-label">正答率</div>', unsafe_allow_html=True)
        with col3:
            if score_pct >= 80:
                grade, color = "優秀", "#166534"
            elif score_pct >= 60:
                grade, color = "合格", "#D97706"
            else:
                grade, color = "要復習", "#991B1B"
            st.markdown(f'<div class="score-display" style="color:{color};font-size:1.6rem">{grade}</div>', unsafe_allow_html=True)
            st.markdown('<div class="score-label">評価</div>', unsafe_allow_html=True)
        
        st.divider()
        
        # 問題ごとの振り返り
        st.markdown("### 📝 振り返り")
        for i, q in enumerate(questions):
            user_ans = st.session_state.answers.get(i, "（未回答）")
            correct_key = q.get("correct", "")
            is_correct = user_ans.startswith(correct_key)
            
            icon = "✅" if is_correct else "❌"
            with st.expander(f"{icon} Q{i+1}: {q['question'][:50]}..."):
                st.markdown(f"**あなたの回答:** {user_ans}")
                correct_choice = next((c for c in q.get("choices", []) if c.startswith(correct_key)), correct_key)
                st.markdown(f"**正解:** {correct_choice}")
                if "explanation" in q:
                    st.markdown(f"**解説:** {q['explanation']}")
        
        st.divider()
        col1, col2 = st.columns(2)
        with col1:
            if st.button("🔄 もう一度同じ問題", use_container_width=True):
                st.session_state.current_q = 0
                st.session_state.answers = {}
                st.session_state.quiz_finished = False
                st.rerun()
        with col2:
            if st.button("🎲 新しい問題を生成", use_container_width=True):
                st.session_state.quiz_started = False
                st.session_state.questions = []
                st.rerun()

elif not st.session_state.quiz_started:
    # --- ウェルカム画面 ---
    st.markdown("""
    <div style="text-align:center; padding: 3rem 0; color: #6B7280;">
        <div style="font-size: 3rem; margin-bottom: 1rem;">📋</div>
        <div style="font-size: 1.05rem; margin-bottom: 0.5rem; color: #1A1A1A; font-weight: 500;">使い方</div>
        <ol style="text-align: left; display: inline-block; line-height: 2.2; font-size: 0.9rem; color: #374151;">
            <li>手順書ファイル（docx/pdf）を <strong style="color:#D97706">アップロード</strong></li>
            <li>問題数・形式を選んで <strong style="color:#D97706">「問題を生成する」</strong> を押す</li>
            <li>問題に答えて理解度を確認</li>
        </ol>
        <br>
        <div style="font-size: 0.8rem; color: #9CA3AF;">
            APIキーは .env.local ファイルに ANTHROPIC_API_KEY として設定してください
        </div>
    </div>
    """, unsafe_allow_html=True)
