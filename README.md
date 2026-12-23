# Payload Generator v0.4.0

UKC の 18 フェーズと MITRE ATT&CK の分類名を参照しながら、TLPT 実務で使うプロシージャのコマンド例・成果物・注記を確認し、プレースホルダーに値を入れてクリップボードへコピーするための単一 HTML ツールです。ビルドすると `dist/site/index.html` を生成します。サーバーや外部通信は不要で、入力値はブラウザー内の表示にだけ使い、保存・送信は行いません。表示したコマンドの実行やペイロードの生成は行いません。

## 画面の概要

- 全 18 フェーズのうち、見本がある 15 フェーズ（3〜17）で 129 グループ・348 件を表示します。左のツリーでテクニックとプロシージャを選び、右のプレビューで内容を確認します。見本は Windows 10/11・Server 2019/2022 を想定した Windows ネイティブ手順に加え、プロキシチェーン経由で運用ホストから実行する Linux/Python 製 AD ツール（impacket、nxc、certipy、bloodhound-python 等）の例を含みます。クラウド専用・Linux ローカル権限昇格・モバイル等の見本は含めません。
- 横レールには 18 フェーズの正式な英語名を番号付きで表示し、IN（初期侵入）・THROUGH（内部伝播）・OUT（目的遂行）の 3 帯を見出しと控えめな色（ローズ／アンバー／ティール）で区別します。各帯は `role="group"` と帯名の `aria-label` を持ち、帯見出しは狭い画面でも省略しません。現在フェーズは反転表示です。
- レールは常に 1 段のストリップで、広い画面では 3 帯を横幅に配分し、狭い画面・低い高さではセル幅を保って横スクロールします。フェーズ名は 11px 以上を目安にし、セルは最長単語より狭くならないようにしています。表示例のないフェーズは「例なし」を併記し、読めるコントラストを保ちます。横スクロールはキーボードの左右矢印・Home/End でも操作できます。
- 幅 700px 以下では 2 列固定をやめて 1 列にし、ページ全体の縦スクロールで本文に到達できるようにします。高さが低い画面（720×430 など）でも、選択中のプロシージャ名・参照技法（ID・英語名・日本語名）・注意書きは省略せず、1 行に詰めて表示します（全文は `title` でも確認可能）。設定モーダルの説明も低い高さでは 1 行要約に切り替わります。
- 左ツリーでは `T1566.001` などのサブテクニックを、親テクニック `T1566 Phishing` の下に開閉可能な入れ子で表示します。親名は `src/data/attack-catalog.json` から取得し（親 ID はビルド時に存在を検証）、分類や親の開閉は現在の選択を変更しません。閉じた分類・親の下に選択中の見本がある場合は、その見本だけを「選択中」として表示に残します。親の件数は「サブテクニック N 件」、分類の件数は「見本 N 件」として単位と `aria-label` で区別します。キーボードでは左右矢印で親・分類を開閉できます。
- 見本の種類は常設の凡例で `A` = 成果物・ファイル、`C` = コマンド例、`N` = 注記 と示します。右プレビューの先頭ラベルも同じ文字と日本語名（例: `C コマンド例`）で統一し、各見本ボタンの `aria-label` にも種類と名前を含めます。ホバーや `title` だけに依存しません。ラベルは 60 文字以内に収め、危険度や前提は先頭の接頭辞で示します（`【高リスク】` 重大な影響・高検知、`【要管理者】` 管理者権限前提、`【非推奨】` 旧式・高検知のため現行手段を優先、`【ROE必須】` 事前承認が必要、`【要確認】` 環境・バージョン依存）。
- 編集できるのは 8 項目（LHOST、LPORT、RHOST、RPORT、USER、DOMAIN、PID、EXFIL）です。初期値はすべて空で、各項目には日本語の補足と入力例を表示します。PASS は固定マスク（`****`）で、入力できません。
- 右ペインには、選択中のプロシージャのテンプレートに含まれる `{{KEY}}` のうち、編集可能な 8 項目だけをインライン入力欄として表示します。プレースホルダーのないプロシージャでは入力欄を表示しません。PASS は入力欄にせず、必要な手順でのみ固定マスクとして表示します。入力欄には適用済みの値を表示し、空欄には「未入力」と入力例を示します。
- 右のインライン入力と設定モーダルは適用済みの状態 `applied` を共有します。右の入力に有効な値を入れると、プレビュー・設定状態バッジ・件数・設定モーダルの値へ即時反映されます。不正な値は適用済みの状態やプレビューを変更せず、その欄の下にエラーを表示します。設定モーダルで「適用」した値は右のインライン入力にも反映されます。
- 右上の「設定」ボタンから設定モーダルを開きます。8 項目は入力中に検証され、LPORT/RPORT は 1〜65535 の整数、PID は正の整数である必要があります。全角数字は NFKC で半角に正規化して扱います。空欄は未設定として有効です。
- 設定モーダルで「適用」すると 8 項目を再検証し、不正な項目があればモーダルを閉じずに最初の不正な入力へフォーカスし、その欄の個別エラーと `role="alert"` の概要を表示します。不正な値は `applied`・プレビュー・コピー内容に入りません。maxlength を超える貼り付けは超過分を切り詰め、その旨をその欄に通知します。
- 設定モーダルのフッターは左から「ステータス」「クリア」、スペーサー、「キャンセル」「適用」の順です。「クリア」は 8 項目の入力を空にするだけで、「適用」するまでプレビューには反映されません（`aria-label`/`title` にその旨を記載）。「キャンセル」・✕・Esc は未適用の編集を破棄し、再度開くと適用済みの値に戻ります。モーダルを開くと最初の入力（LHOST）へフォーカスし、入力欄で Enter を押すと適用します。Tab フォーカスはモーダル内を循環します。
- 設定状態のバッジ（未設定／設定 n/8／設定済み）とモーダルの件数は、有効な値だけを数えます。全項目が空なら「未設定」です。
- 未入力のプレースホルダー（`{{LHOST}}` など）は、プレビュー本文の中で通常の値と区別できるよう、背景・破線下線・枠線で強調します。プレビュー付近には「未入力: LHOST, LPORT」のように不足項目を短く表示します。
- プレビュー本文は `white-space: pre-wrap` で改行を保持し、画面表示とコピー内容を一致させます。コピーボタンは本文（種類ラベルを除く）をそのままコピーします。未入力トークンが残っている場合もコピーできますが、「コピーしました。未入力 N件（...）を含みます。」と警告し、次の操作まで表示を残します。コピー失敗時は「コピーできませんでした。本文を選択してコピーしてください。」と回復手段を表示し、こちらも自動では消しません。ボタンの幅は状態にかかわらずほぼ一定です。
- 詳細パネルの末尾に、選択中のエントリの参考リンク（1〜4 件）を「参考リンク N件」と注記「外部サイト・新しいタブで開きます」で表示します。1 行 1 件の縦リストでラベルとドメインを表示し、1〜3 件は全件、4 件以上は先頭 3 件と「ほか N 件を表示」の折りたたみに分けます。リンクは新しいタブ（`target="_blank"` / `rel="noopener noreferrer"`）で開き、0 件なら欄ごと非表示です。
- 内容欄の見出しは種別によらず「内容」とし、未入力バッジとコピー結果の項目名は入力欄と同じ日本語ラベル（例: 接続先ホスト）で表示します。幅 700px 以下では詳細先頭に「一覧へ戻る」を置き、高さ 560px 以下では余白を詰めて「参考 N」から参考リンクへ移動できます。
- 入力欄の枠線には専用トークン `--input-line` を使い、入力背景に対して 3:1 以上のコントラストを確保しています。通常の装飾罫（`--line`）とは分けています。フォーカスリング、`forced-colors` 時の選択枠線、`pointer: coarse` 時の 44px 目安のタップ領域にも対応します。
- スキップリンクは DOM の先頭にあり、最初の Tab でフォーカスできます。プレビュー本文のライブ通知は短い専用の status 領域（表示中のプロシージャ名）に分け、コピー結果は別の status 領域で通知します。
- CSP により外部通信・フォーム送信・埋め込みリソースを禁止し、インラインの script/style は SHA-256 ハッシュで整合性を確認します。コピー機能に必要なクリップボード書き込みとコピー限定フォールバック以外の書き込み API は使いません。旧 ATT&CK 参照 UI とカタログ同梱はありません。

## ファイル構成

```text
tlpt-payload-generator/
├─ .github/workflows/
│  ├─ pages.yml
│  └─ ci.yml
├─ src/
│  ├─ template.html
│  ├─ build.py
│  └─ data/
│     ├─ payload-commands.yaml
│     ├─ attack-catalog.json
│     └─ MITRE-LICENSE.txt
├─ tools/
│  └─ package.py
├─ requirements.txt
├─ .gitignore
└─ README.md
```

実行時に `dist/site/index.html` を生成します。`dist/` は `.gitignore` の対象で、リポジトリにはコミットしません。

| パス | 内容 |
| --- | --- |
| `.github/workflows/pages.yml` | main への取り込み時にビルド・検証し、GitHub Pages へデプロイするワークフロー。`actions/configure-pages` で Pages 設定を確認し、手動実行（`workflow_dispatch`）にも対応。 |
| `.github/workflows/ci.yml` | Pull Request でビルド・検証のみを実行するワークフロー。Pages へのデプロイは行わない。 |
| `src/template.html` | 画面の HTML・CSS・JS テンプレート。`DATA` と script/style ハッシュを差し込みます。右ペインのインライン入力は実行時に JavaScript で生成します。 |
| `src/build.py` | `src/template.html` と `src/data/*` を読み、`dist/site/index.html` を生成するビルドスクリプト。 |
| `src/data/payload-commands.yaml` | 表示内容の YAML 正本。18 フェーズ、129 グループ、348 件の見本と各エントリの参考リンク（1〜4 件）を管理します。PyYAML の安全なローダーで読み込み、重複キーはビルドエラーになります。 |
| `src/data/attack-catalog.json` | 技法 ID・英語名・日本語名の参照カタログ。 |
| `src/data/MITRE-LICENSE.txt` | MITRE ATT&CK の著作権表示・利用条件。 |
| `tools/package.py` | ビルドと検証の入口。`--check` で既存出力と再生成結果の一致および安全検査を実行。`--help` で使い方を表示。 |
| `requirements.txt` | Python 依存関係。`PyYAML==6.0.1` を記載します。 |
| `.gitignore` | `dist/`、`__pycache__/`、`*.pyc`、`.venv/` などを除外。 |
| `README.md` | 本ファイル。 |

## データ更新と自動デプロイ

1. `src/data/payload-commands.yaml` を編集します（フェーズ、グループ、サンプル、参考リンクの追加・修正）。YAML は 2 スペースインデント・ブロックスタイルで記述し、マッピングの重複キーは使えません。各エントリには `references: [{label: "...", url: "https://..."}]` を 1〜4 件記載します。
2. 変更を `main` に取り込みます（push またはマージ）。
3. `main` で `src/**`、`tools/package.py`、`requirements.txt`、`.github/workflows/pages.yml` の変更を検知して GitHub Actions のデプロイワークフローが起動します。
4. build ジョブが `requirements.txt` の依存関係をインストールし、Pages 設定を確認したうえで `python3 tools/package.py` により生成し、`python3 tools/package.py --check` で検証して、`dist/site` を Pages アーティファクトとしてアップロードします。
5. deploy ジョブが GitHub Pages（`github-pages` 環境）へ配信します。配信内容は `dist/site/index.html` のみです。Actions タブから `workflow_dispatch` で手動実行もできます。デプロイの同時実行は `group: pages` で直列化し、実行中のデプロイを中断しないよう `cancel-in-progress: false` としています。

Pull Request では `.github/workflows/ci.yml` が `src/**`、`tools/package.py`、`requirements.txt`、`.github/workflows/pages.yml`、`.github/workflows/ci.yml` の変更を対象に、`requirements.txt` の依存関係をインストールしたうえで `contents: read` 権限でビルドと `--check` 検証だけを実行します。Pages へのデプロイは行いません。

技法の見出しと参照情報（ID・英語名・日本語名）は `src/data/attack-catalog.json` の名称を優先して解決します。YAML の `technique_name` は表示名の上書きには使われず、カタログの Enterprise 英語名と完全一致することをビルド時に検証します。カタログに存在しない技法 ID・サブテクニックの親 ID、重複またはフェーズ接頭辞と不一致の見本 ID、件数不一致、YAML の重複キーはビルドエラーになります。

データ品質は次の点もビルド時に検証します。

- 見本の本文・ラベルが空でないこと、本文がラベルと同一でないこと、本文の完全重複・ラベルの重複がないこと。
- ラベルが 60 文字以内で `{{...}}` を含まず、種別接頭辞（`（note）` など）が本文・ラベルに混ざっていないこと。
- 未定義の `{{TOKEN}}` を使わないこと。`<BASE64>` や `<NTLM_HASH>` などの非標準プレースホルダを使う見本は、ラベルに置換必須であることを明記すること。
- コマンド例（`cmd`）の本文に日本語注記の括弧や `→`、省略記号 `...` を混ぜないこと。
- エントリがフェーズ昇順・フェーズ内はテクニック ID 昇順で並び、見本 ID がフェーズごとに `<phase>-NN` の連番であること。
- 各エントリの `references` が 1〜4 件で、各項目が `label` と `url` のみを持ち、`label` は 80 文字以内、`url` は `https://` の絶対 URL（ユーザー情報付き・空白・制御文字を含まない）であること。同一エントリ内の URL 重複もビルドエラーになります。

`wmic` は現行の `Get-CimInstance` / `Invoke-CimMethod` に更新し、`certutil -urlcache`、`bitsadmin`、`mshta`、`regsvr32`、`rundll32` の JavaScript 実行などのレガシー手法は `【非推奨】` を付けて代替手段と検知上の注意を示します。`RPORT` は SSH 接続・SCP 転送（`ssh.exe -p {{RPORT}}`、`scp.exe -P {{RPORT}}`）や公開 RDP 接続（`mstsc /v:{{RHOST}}:{{RPORT}}`）の見本で使用します。`PASS` は固定マスク（`****`）のままで、入力欄は設けません。

### 対象プラットフォーム方針とフェーズ17・18

- 実行環境は Windows 10/11・Server 2019/2022 を中心とし、Windows ネイティブ手順に加えて、プロキシチェーン（`proxychains4` / `proxychains` 等）経由で運用ホストから実行する Linux/Python 製 AD ツール（impacket、nxc、certipy、bloodhound-python 等）の手順を含めます。Linux ローカル権限昇格（`T1059.004 Unix Shell` 等）、macOS 固有、クラウド資格情報専用、モバイル/ICS 領域は引き続き対象外です。
- フェーズ17 Impact には `T1489 Service Stop`、`T1529 System Shutdown/Reboot`、`T1531 Account Access Removal` を、破壊的なコマンドを載せない注記専用（`note` のみ、`【ROE必須】`、隔離環境・ROE・対象限定を明記）で追加しました。フェーズ17の見本にコマンド本文はありません。
- フェーズ18 Objectives は ATT&CK テクニックに対応しない目的達成フェーズのため、コマンドなしの空のまま維持します。ビルドと検証はフェーズ3〜17の全フェーズに1件以上あることを要求し、フェーズ18が空であることを許容します。

### 追加した高優先度カテゴリ（P2）

監査レポートの 6.1 高優先度を基本に、Windows/AD 向けカテゴリを追加しました。

- 初期アクセス（P3）: `T1078.002 Domain Accounts`、`T1078.003 Local Accounts`、`T1133 External Remote Services`、`T1190 Exploit Public-Facing Application`
- 永続化（P6）: `T1505.003 Web Shell`、`T1546.008 Accessibility Features`
- 権限昇格（P11）: `T1134 Access Token Manipulation`、`T1574.001 DLL`、`T1574.008 Path Interception by Search Order Hijacking`、`T1574.009 Path Interception by Unquoted Path`、`T1574.010 Services File Permissions Weakness`、`T1574.011 Services Registry Permissions Weakness`
- 資格情報アクセス（P13）: `T1003.006 DCSync`、`T1552.001 Credentials In Files`、`T1552.006 Group Policy Preferences`、`T1558.003 Kerberoasting`、`T1558.004 AS-REP Roasting`
- 探索（P10）: `T1018 Remote System Discovery`、`T1033 System Owner/User Discovery`、`T1087.002 Domain Account`、`T1069.002 Domain Groups`、`T1135 Network Share Discovery`、`T1482 Domain Trust Discovery`
- 横展開（P14）: `T1021.003 Distributed Component Object Model`、`T1021.004 SSH`、`T1550.003 Pass the Ticket`
- C2・踏み台（P8〜9）: `T1219 Remote Access Tools`、`T1071.004 DNS`、`T1095 Non-Application Layer Protocol`、`T1102 Web Service`（P8）、`T1572 Protocol Tunneling`（P9）
- 収集（P15）: `T1056.001 Keylogging`、`T1039 Data from Network Shared Drive`、`T1114 Email Collection`
- 持ち出し（P16）: `T1567 Exfiltration Over Web Service`、`T1537 Transfer Data to Cloud Account`

高リスク操作（DCSync、Kerberoasting、AS-REP Roasting、Pass the Ticket、トークン操作、資格情報窃取、Web Shell、アクセシビリティ機能差替え、キーロガー、Web/クラウド持ち出し等）には `【高リスク】`／`【ROE必須】`／`【要確認】` の接頭辞を付け、管理者権限や事前承認の前提をラベルまたは本文に明記しています。ラベルは 60 文字以内、コマンド本文はコピー可能な形に限定し、手順・前提は `note` に分けています。

### TLPT レビューでの追加・修正

MITRE ATT&CK、Atomic Red Team、LOLBAS、HackTricks、PayloadsAllTheThings、The Hacker Recipes、WADComs などの公開資料と、TIBER-EU／DORA TLPT の検証観点を照らし、Windows/AD の TLPT で再現価値の高い TTP を追加・修正しました。

- 永続化: `T1197 BITS Jobs`、`T1546.013 PowerShell Profile`、`T1546.015 COM Hijacking`
- 防御回避: `T1564.004 NTFS File Attributes`（代替データストリーム）
- 踏み台: `T1090 Proxy` に SSH 動的 SOCKS と netsh portproxy、`T1572 Protocol Tunneling` に SSH リモートポートフォワード
- 探索: `T1016 System Network Configuration Discovery`、`T1046 Network Service Discovery`、`T1124 System Time Discovery`、`T1201 Password Policy Discovery`、`T1518.001 Security Software Discovery`、`T1615 Group Policy Discovery`、`T1654 Log Enumeration`、`T1082` の更新プログラム確認、`T1217` の Edge/Firefox 探索
- 資格情報アクセス: `T1003.004 LSA Secrets`、`T1003.005 Cached Domain Credentials`、`T1552.002 Credentials in Registry`、Rubeus による Kerberoast/AS-REP、Chrome の Login Data 複製
- 横展開・持ち出し: Restricted Admin RDP、`winrs`、`T1029 Scheduled Transfer`
- 既存コマンドの修正: Procdump/PsExec の `-accepteula` 追加、Invoke-WebRequest の `-UseBasicParsing`、MSBuild/InstallUtil のフルパス化、rundll32 JavaScript の `document.write();` 追加、VM 判別への Hyper-V 追加、ブラウザ資格情報注記の App-Bound Encryption 追記、VSS 注記の誤記修正

### Orange Cyberdefense AD Mindmap レビューでの追加

Orange Cyberdefense の AD mindmap（2025-03 版、`ocd-mindmaps/excalimap/mindmap/ad/*.md` と `conf.yml`）を確認し、Windows ネイティブの未収録手順を追加しました。

- 新規エントリ（3 エントリ / 9 見本）
  - `T1649 Steal or Forge Authentication Certificates`（P13、ADCS の CA 情報確認・脆弱なテンプレート列挙・証明書要求・ROE 注記）
  - `T1072 Software Deployment Tools`（P14、SharpSCCM によるサイト情報確認・クライアントプッシュ・ROE 注記）
  - `T1563.002 RDP Hijacking`（P14、`tscon.exe` によるセッション引き継ぎ・ROE 注記）
- 既存エントリへの追加見本（10 エントリ / 16 見本）
  - `T1098`: `net group "Domain Admins" ... /add /domain` と ACL 悪用の前提注記
  - `T1087.002`: SharpHound による AD 情報収集と前提注記
  - `T1201`: `Get-ADDefaultDomainPasswordPolicy` / `Get-ADFineGrainedPasswordPolicy`
  - `T1482`: .NET の `GetAllTrustRelationships()` によるトラスト列挙
  - `T1003.001` / `T1003.002` / `T1003.004`: mimikatz による LSASS・SAM・LSA シークレット取得
  - `T1558.001`: トラストキー取得と SID-History 付き Golden Ticket、ROE 注記
  - `T1550.002`: Rubeus による Overpass the Hash
  - `T1550.003`: Rubeus によるチケットダンプと S4U 委任悪用
- 追加した OCD リファレンス（13 件）は `adcs.md`、`acl.md`、`valid_user.md`、`authenticated.md`、`trusts.md`、`admin.md`、`lat_move.md`、`sccm.md` の該当ページです。
- 当初は Linux/Python 製ツールを Windows 専用方針のため見送りましたが、その後のオーナー承認でプロキシチェーン経由の追加対象となりました（次節）。脆弱性エクスプロイト（Zerologon・PrintNightmare・ProxyShell・Log4Shell・Veeam 等）、DSRM・Skeleton Key・Custom SSP など認証基盤の広範な改変、MSSQL/OUned/GMSA/LAPS など手順・ATT&CK 対応が不明確なものは引き続き見送っています。既収録の Kerberoast・AS-REP・DCSync・GPP cpassword・nltest／GPResult 等は重複を避けて見送りました。

### Orange Cyberdefense AD Mindmap レビューでの追加（Linux/Python ツール編）

オーナー承認により、プロキシチェーン経由で運用ホストから実行する Linux/Python 製 AD ツールも追加対象としました。Windows ネイティブ手順と既存の ATT&CK マッピング・フェーズ構成は維持しています。

- 新規エントリ（5 エントリ / 20 見本）
  - `P13 T1110.002 Password Cracking`（25 見本）: hashcat による LM / NTLM / NetNTLMv1 / NetNTLMv2 / Kerberos TGS（RC4・AES128・AES256）/ AS-REP / MS-Cache v2 / Timeroast / SCCM PXE（AES128・AES256）解析、ルール・マスク・`--show` 例、john による LM / NetNTLMv1 / NetNTLMv2 / krb5tgs / krb5asrep / mscash2 / timeroast 解析、モード対応と ROE 注記
  - `P13 T1110.003 Password Spraying`（3 見本）: `proxychains4 nxc` と `kerbrute` によるスプレー、ロックアウト前提の ROE 注記
  - `P14 T1557.001 Name Resolution Poisoning and SMB Relay`（4 見本）: `responder`、`mitm6`、`proxychains4 ntlmrelayx.py`、MITM/リレーの ROE 注記
  - `P14 T1187 Forced Authentication`（4 見本）: `proxychains4 petitpotam.py` / `coercer.py` / `printerbug.py`、強制認証の ROE 注記
  - `P6 T1136.002 Domain Account`（3 見本）: `proxychains4 addcomputer.py`、`rbcd.py`、Domain Account/RBCD の ROE 注記
- 既存エントリへの追加見本（27 エントリ / 33 見本）
  - 資格情報アクセス: `T1003.001`（nxc lsassy）、`T1003.002`（nxc --sam）、`T1003.003`（secretsdump.py NTDS）、`T1003.004`（nxc --lsa）、`T1003.005`（secretsdump.py キャッシュ）、`T1003.006`（secretsdump.py DCSync）、`T1552.006`（Get-GPPPassword.py）、`T1558.001`（ticketer.py）、`T1558.003`（GetUserSPNs.py・targetedKerberoast.py）、`T1558.004`（GetNPUsers.py）、`T1649`（certipy find/req）
  - 探索・収集・アカウント操作: `T1069.002`（ldeep）、`T1087.002`（bloodhound-python・nxc --users）、`T1201`（nxc --pass-pol）、`T1482`（lookupsid.py）、`T1083`（nxc spider_plus）、`T1135`（nxc --shares）、`T1098`（pywhisker）
  - 横展開・実行: `T1021.002`（smbclient.py）、`T1021.003`（dcomexec.py）、`T1021.006`（nxc winrm）、`T1047`（wmiexec.py）、`T1569.002`（psexec.py・smbexec.py）、`T1550.002`（psexec.py -hashes）、`T1550.003`（getST.py・KRB5CCNAME で secretsdump.py）、`T1053.005`（atexec.py）、`T1072`（sccmhunter.py・PXEThief）
- プロキシチェーン表記: 外部接続を伴う Linux/Python ツールは `proxychains4 <tool>` 形式で例示し、SOCKS/HTTP プロキシ経由の運用を想定しています。`responder`・`mitm6`・`kerbrute` など L2/特定プロトコルやオフラインの `hashcat`/`john` は、プロキシチェーンの適用外として注記・コマンド形式で区別しています。
- 参照元: OCD mindmap の該当ページ（`mitm.md`、`authenticated.md`、`crack_hash.md`、`valid_user.md`、`lat_move.md`、`dom_admin.md`、`admin.md`、`know_vuln_auth.md`、`delegation.md`、`no_creds.md` 等）と MITRE ATT&CK / Atomic Red Team、必要に応じて The Hacker Recipes を追加しています。
- 引き続き追加しないもの: 脆弱性エクスプロイト（Zerologon、PrintNightmare、ProxyShell、Log4Shell、Veeam 等）、認証基盤の広範な改変（Skeleton Key、Custom SSP、DSRM バックドア等）、Linux ローカル権限昇格・macOS・クラウド専用・モバイル/ICS 領域。

### 低頻度・陳腐化 TTP の削除

TLPT／レッドチーム実務での使用頻度と検知・検証価値を見直し、以下を削除しました。

- エントリ: `T1546.009 AppCert DLLs`、`T1547.004 Winlogon Helper DLL`、`T1218.003 CMSTP`、`T1218.008 Odbcconf`、`T1218.009 Regsvcs/Regasm`
  - 現行の Windows 10/11・Server 2019/2022 環境での利用機会が限られ、代替手段（Run キー／サービス、`rundll32`／`regsvr32`、`InstallUtil` 等）で検証を代替できるため。AppCert DLLs と Winlogon 改変は再起動・ログオン不能など影響が大きく、実務での反復利用に向きません。
- 見本: PowerShell 2.0 ダウングレード（`T1059.001`）、`pcalua` 経由実行（`T1202`）
  - PowerShell 2.0 エンジンは対象 OS で既定無効・削除済み、`pcalua` は環境により存在せず挙動が不安定なため削除しました。`T1059.001` と `T1202` のエントリは現行手段（PowerShell の通常実行、`forfiles`）を残して維持しています。
- 一方、`certutil -urlcache`、`bitsadmin`、`mshta`、`regsvr32`、`rundll32` の JavaScript 実行などは実在アクターによる使用が継続し、検知・検証価値が高いため `【非推奨】` 付きで残しています。

### 参考リンク（References）

各エントリには、その手法・コマンドに対応する公開資料への参考リンクを 1〜4 件付与しています（合計 311 件、129 エントリすべてに 1 件以上）。

- 内訳: MITRE ATT&CK 129 件、Atomic Red Team 110 件、Orange Cyberdefense AD Mindmap 31 件、LOLBAS 13 件、HackTricks 10 件、The Hacker Recipes 9 件、PayloadsAllTheThings 7 件、ired.team 1 件、hashcat Wiki 1 件。
- 全 URL は実在・到達可能であることを確認済みです。固有ページが見つからないエントリは MITRE ATT&CK の該当技術ページを確実なリファレンスとして使っています。GTFOBins は Linux ローカル権限昇格向けで本データの AD 手順には該当しないため使用していません。
- URL はビルド時に `urlsplit` で `https`・ホスト必須・資格情報なし・制御文字なしを検証し、`tools/package.py --check` でも生成データを再検証します。画面側でも `new URL()` で `https:` のみを許可して描画します。
- 画面では詳細パネル末尾（コピー結果の下）に「参考リンク N件」と注記「外部サイト・新しいタブで開きます」を表示します。1 行 1 件の縦リストで、1〜3 件は全件表示、4 件以上は先頭 3 件と `<details>`（「ほか N 件を表示」）に分けます。各リンクは `target="_blank" rel="noopener noreferrer"` で開き、スクリーンリーダー向けに外部サイト・新しいタブで開く旨を付加します。
- 参考リンクが 0 件の場合は欄ごと非表示になります。入力やコピーによる再描画では折りたたみ状態を保持し、見本を切り替えたときだけ再描画します。

### 残る中・低優先度候補

中優先度の一部は上記レビューで追加しました。未追加の中優先度候補には、初期アクセス（`T1566.003`、`T1566.004`、`T1078.004`、`T1195`）、実行（`T1059.005`〜`.007`、`T1204.004`、`T1106`）、永続化（`T1547.005`、`T1546.007`、`T1546.016`）、権限昇格（`T1548.001`、`T1548.003`、`T1548.004`、`T1611`）、防御回避（`T1027.006`、`T1027.010`、`T1036.005`、`T1218.001`、`T1218.002`、`T1218.012`、`T1218.014`）、資格情報アクセス（`T1003.007`、`T1003.008`、`T1552.004`、`T1552.005`、`T1606`、`T1528`）、横展開（`T1021.005`、`T1021.007`、`T1021.008`、`T1550.004`、`T1534`）、C2（`T1071.002`、`T1071.003`、`T1001`、`T1090.001`〜`.004`、`T1568`、`T1665`）、収集（`T1119`、`T1074.001`、`T1530`、`T1185`、`T1602`、`T1025`）、持ち出し（`T1020`、`T1030`、`T1048.001`、`T1048.003`）があります。低優先度・あえて載せない方針のものとして、破壊的影響（`T1485`、`T1486`、`T1490`、`T1496`、`T1498`、`T1499`）、証跡・防御機能の改変（`T1685`、`T1686`、`T1553`、`T1070.006`）、認証基盤の改変（`T1556`）、モバイル/ICS 領域などがあり、ROE・隔離環境・対象限定なしには追加しない方針です。

## ローカルでのビルドと確認

Python 3.11 以降（GitHub Actions では 3.12）と PyYAML 6.0.1 を使用します。依存関係は `requirements.txt` に記載しており、`src/build.py` は YAML の正本 `src/data/payload-commands.yaml` を PyYAML の安全なローダー（`SafeLoader` 相当、重複キー検出付き）で読み込みます。

```sh
python3 -m pip install --disable-pip-version-check -r requirements.txt
python3 tools/package.py
python3 tools/package.py --check
```

- `python3 tools/package.py` は `src/template.html` と `src/data/*` から `dist/site/index.html` を生成し、内容を検証します。同じ入力からは常に同じ HTML が生成されます。
- `python3 tools/package.py --check` は既存の `dist/site/index.html` を再生成結果とバイト単位で比較し、単一 HTML、script/style ハッシュと CSP、script ブロック数、examples の件数・形（18 フェーズ・フェーズ3〜17の129グループ・348件・フェーズ18は空、サブテクニックの親参照）、カタログとの ID・名称一致とサンプル ID の一意性・形式、参考リンク（1〜4 件・ラベルと URL・https のみ・重複なし）、ラベルの長さ・重複・空本文の不在、本文の完全重複の不在、静的な8個の input とフィールド順、PASS 固定マスク、設定ダイアログと設定ボタン、旧参照 UI／カタログの不在、外部通信・フォーム・危険 API の不在（許可するクリップボード書き込みとコピー限定フォールバック以外）、プライベートパス・未置換プレースホルダの不在、バージョンを検証します。右ペインのインライン入力は実行時生成のため、静的な input 数の検証は従来どおり 8 個です。ファイルは変更しません。
- `python3 tools/package.py --help` は使い方を表示します。
- `python3 src/build.py` でも同じ HTML を生成できます（任意で出力先パスを指定可能）。

## ローカルプレビュー

`dist/site/index.html` をブラウザーで直接開くか、ローカルサーバーを立てて確認します。

```sh
python3 -m http.server 8000 --directory dist/site
```

ブラウザーで `http://localhost:8000/` を開きます。外部ネットワークへの通信は行いません。クリップボード機能は `file://` で制限される環境があるため、その場合は上記のローカルサーバー経由で確認してください。
