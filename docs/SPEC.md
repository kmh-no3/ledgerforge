# LedgerForge 仕様（v0.1）

## 1. 背景 / 課題
SAP導入プロジェクトでFIの設計・カスタマイズレビューを行う中で、知識が「設定項目の暗記」に偏ると、設計の整合性や例外運用（締め・取消・差額・移行差異）で判断が鈍る。  
そこで、**FIの骨格（仕訳・期間・台帳・サブレジャ→GL）を自作**し、レビュー観点を“実装由来”で定着させる。

## 2. ゴール / 非ゴール
### ゴール
- **GLを中心に**、AP/ARのサブレジャイベントがGLに落ちるまでを実装
- 伝票番号、会計年度、期間、取消、消込、統制勘定の基本を再現
- “導入で議論になるポイント”をルール化し、テスト可能にする

### 非ゴール
- SAP画面・テーブル名の再現（学習効率が落ちるため優先しない）
- CO/AA/ML等の深掘り（フェーズを分ける）
- 大規模パフォーマンス最適化（学習優先）

## 3. フェーズ計画（MVP → 拡張）
### Phase 0：GLコア（MVP）
- 会社コード / 通貨 / 会計年度 / 期間
- 勘定科目（BS/PL、オープンアイテム管理）
- 仕訳転記（ヘッダ/明細、貸借一致）
- 期間オープン/クローズ
- 採番（会社コード×年度×伝票タイプ）
- 取消（逆仕訳を自動生成）

### Phase 1：AP/ARサブレジャ（最小）
- BP（得意先/仕入先）
- 請求書（AP/AR）
- 支払/入金
- 消込（Open Item Clearing）
- 統制勘定（Recon Account）整合の担保

### Phase 2：税・差額・例外
- 税コード（外税/内税、簡易）
- 端数差額の吸収勘定
- 消込差額（Write-off）
- 締め後の例外（権限・ログ）

## 4. ドメインモデル（案）
### エンティティ一覧
- `CompanyCode`（会社コード、通貨、会計年度バリアント）
- `FiscalYearVariant` / `PostingPeriod`（期間）
- `GLAccount`（科目、BS/PL、open_item_managed）
- `DocumentType`（伝票タイプ、採番レンジ）
- `NumberRange`（年度×タイプ×連番）
- `JournalEntryHeader`
- `JournalEntryItem`
- `BusinessPartner`（type: CUSTOMER/VENDOR）
- `SubledgerDocument`（AP/ARの原票）
- `OpenItem`（未消込明細）
- `ClearingDocument`（消込イベント）
- `AuditLog`（操作履歴）

### ER図（Mermaid）
```mermaid
erDiagram
  CompanyCode ||--o{ JournalEntryHeader : posts
  JournalEntryHeader ||--o{ JournalEntryItem : has
  CompanyCode ||--o{ GLAccount : owns
  CompanyCode ||--o{ DocumentType : defines
  DocumentType ||--o{ NumberRange : uses

  BusinessPartner ||--o{ SubledgerDocument : issues
  SubledgerDocument ||--|| JournalEntryHeader : generates

  JournalEntryItem ||--o{ OpenItem : may_create
  ClearingDocument ||--o{ OpenItem : clears
  JournalEntryHeader ||--o{ AuditLog : recorded
```

## 5. 主要ビジネスルール（レビュー観点直結）
### 5.1 仕訳転記（GL）
- 1伝票内で **借方合計＝貸方合計**（通貨別）
- `posting_date`から会計年度・期間を決定
- 期間クローズ中は転記不可（権限で例外可にする余地）

### 5.2 採番
- 採番キー例: `company_code + fiscal_year + document_type`
- 連番は欠番許容（※監査上の扱いはログで担保）

### 5.3 取消（Reversal）
- 取消は“新規伝票”で行う（元伝票参照を保持）
- 取消伝票は元明細の借貸反転
- 取消可能条件（例: 期間内 / 権限 / 既消込との整合）

### 5.4 サブレジャ→GL
- AP/AR原票は、**統制勘定**に必ず落ちる
- サブレジャ残高と統制勘定残高の整合を保証（検証ジョブ）

### 5.5 消込（Open Item）
- open_item_managed勘定のみ未消込を生成
- 消込は複数明細を束ねられる（同一BP/通貨など制約を持たせる）

## 6. API設計（案）
### GL
- `POST /journal-entries` 仕訳転記
- `GET  /journal-entries/{id}` 伝票照会
- `POST /journal-entries/{id}/reverse` 取消
- `GET  /reports/trial-balance?company_code=&period=` 試算表
- `GET  /reports/gl-balance?account=&period=` 科目残高

### AP/AR
- `POST /ap/invoices` 仕入先請求書
- `POST /ar/invoices` 得意先請求書
- `POST /ap/payments` 支払
- `POST /ar/receipts` 入金
- `POST /clearing` 消込
- `GET  /open-items?bp_id=` 未消込一覧

## 7. 技術スタック（推奨・学習効率優先）
- Backend: **Python + FastAPI**
- DB: **PostgreSQL**
- ORM: SQLAlchemy（or SQLModel）
- Migrations: Alembic
- Local Dev: Docker Compose
- Tests: pytest（ルールをテストで固める）

## 8. Doneの定義（MVP）
- GL転記ができる
- 期間クローズで止まる
- 採番が動く
- 取消が元伝票参照付きで生成される
- 試算表/残高照会が取れる
