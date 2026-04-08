# Ollama移行プラン

## 概要

quiz_app.py のAIバックエンドを Anthropic API → ローカルOllama に切り替える。
APIキー不要、完全ローカルで動作するようにする。

参考: [vibe-local](https://github.com/ochyai/vibe-local) — 外部ライブラリ不要、OpenAI互換APIで直接通信する方式。

## 使用モデル

- `qwen3:8b`（要確認）

## 変更内容

### 1. ライブラリ変更

**削除:**
- `import anthropic`
- `from dotenv import load_dotenv`
- `.env.local` 読み込み関連

**追加:**
- `import urllib.request` / `import urllib.error`（標準ライブラリのみ、外部依存なし）

vibe-local と同様に、外部パッケージを使わず Python 標準ライブラリの `urllib` で
Ollama の OpenAI Chat API 互換エンドポイントを直接叩く。

**requirements.txt から削除:**
- `anthropic`
- `python-dotenv`

### 2. 設定値の変更

```python
# 修正前
ANTHROPIC_MODEL = "claude-haiku-4-5"
load_dotenv(".env.local")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# 修正後
OLLAMA_BASE_URL = "http://localhost:11434"
OLLAMA_MODEL = "qwen3:8b"
```

### 3. generate_quiz() 関数の書き換え

Ollama の OpenAI互換エンドポイント `/v1/chat/completions` を使用（vibe-local方式）：

```python
import urllib.request
import urllib.error

url = f"{OLLAMA_BASE_URL}/v1/chat/completions"
payload = json.dumps({
    "model": OLLAMA_MODEL,
    "messages": [{"role": "user", "content": prompt}],
    "stream": False
}).encode("utf-8")

req = urllib.request.Request(url, data=payload, headers={"Content-Type": "application/json"})
with urllib.request.urlopen(req, timeout=120) as resp:
    result = json.loads(resp.read().decode("utf-8"))
    text = result["choices"][0]["message"]["content"]
```

### 4. APIキーチェック → Ollama接続チェックに変更

```python
def _check_ollama():
    """Ollamaが起動しているか確認"""
    try:
        req = urllib.request.Request(f"{OLLAMA_BASE_URL}/api/tags")
        urllib.request.urlopen(req, timeout=3)
        return True
    except (urllib.error.URLError, OSError):
        return False
```

問題生成ボタン押下時に：
```python
if not _check_ollama():
    st.error("⚠️ Ollamaが起動していません。ターミナルで ollama serve を実行してください。")
```

### 5. UI表示の変更

- スピナーのテキスト: `🤖 Ollama (qwen3:8b) が問題を生成中...`
- 使用メッセージ: `st.caption("✅ Ollama (ローカル) を使用しました")`
- ウェルカム画面: APIキー設定の説明 → Ollamaの起動方法に変更

### 6. .env.local 不要に

- Ollamaはローカル実行のためAPIキー不要
- `.env.local` の読み込み処理を削除

### 7. README.md の更新

- 前提条件に「Ollamaがインストール・起動されていること」を追加
- `ollama pull qwen3:8b` の手順を追加
- APIキー設定の手順を削除

### 8. タイムアウトの考慮

ローカルモデルはAPI呼び出しより遅い可能性がある。
`urllib.request.urlopen` の timeout を長めに設定（120秒〜）。

## 前提条件（ユーザー側）

1. Ollama がインストールされていること（https://ollama.com）
2. `ollama pull qwen3:8b` でモデルをダウンロード済み
3. `ollama serve` で起動中であること（デフォルト: localhost:11434）

## 注意事項

- ローカルモデルはClaudeより応答品質が下がる可能性あり → プロンプトの調整が必要かもしれない
- qwen3:8b のコンテキスト長に注意（テキスト上限の調整が必要かも）
- Gemini関連のコメントアウト済みコードはそのまま残す
