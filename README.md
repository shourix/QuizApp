# 手順書クイズシステム

手順書（docx / PDF）をアップロードすると、Claude API を使って理解度確認クイズを自動生成する Streamlit アプリです。

## 前提条件

- **Python 3.9 以上** がインストールされていること
  - まだの方は [Python公式サイト](https://www.python.org/downloads/) からダウンロード・インストールしてください
  - インストール時に「Add Python to PATH」にチェックを入れてください
- **Git** がインストールされていること
  - まだの方は [Git公式サイト](https://git-scm.com/downloads) からダウンロード・インストールしてください

インストール確認：

```bash
python --version
git --version
```

## セットアップ

### 1. リポジトリをクローン

```bash
git clone https://github.com/shourix/QuizApp.git
cd QuizApp
```

### 2. パッケージをインストール

以下のコマンドで必要なパッケージが一括インストールされます：

```bash
python -m pip install -r requirements.txt
```

`requirements.txt` には以下のパッケージが含まれています：

| パッケージ | 用途 |
|-----------|------|
| streamlit | WebアプリのUI |
| anthropic | Claude API との通信 |
| python-dotenv | `.env.local` からAPIキーを読み込み |
| langchain-community | Word文書（docx）の読み込み |
| langchain-text-splitters | テキストの分割処理 |
| docx2txt | docxファイルのテキスト抽出 |
| PyPDF2 | PDFファイルのテキスト抽出 |

### 3. APIキーを設定

プロジェクトフォルダ直下に `.env.local` ファイルを作成し、Anthropic の API キーを記載してください。

```bash
# .env.local
ANTHROPIC_API_KEY=sk-ant-xxxxxxxx
```

API キーは [Anthropic Console](https://console.anthropic.com/) から取得できます。

> `.env.local` は `.gitignore` に含まれているため、git にはコミットされません。

### 4. アプリを起動

```bash
python -m streamlit run quiz_app.py
```

## 使い方

1. サイドバーから手順書ファイル（docx / PDF）をアップロード
2. 読み込むファイルを選択（複数選択可）
3. 問題数・形式（4択 / ○× / 穴埋め）を設定
4. 「問題を生成する」を押してクイズ開始
5. 全問回答後にスコアと解説を表示

## 対応ファイル形式

- `.docx`（Word文書）
- `.pdf`（テキスト抽出可能な PDF）

※ スキャン画像のみの PDF はテキスト抽出できないため非対応です。
