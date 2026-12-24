# katalalab

katalalabでは、AIの回答の根拠をどう確かめるか、AIエージェントの操作をどう管理するかを研究しています。

## 公開前にリポジトリを検査する

[組織の共通リポジトリ](https://github.com/katalalab/.github)では、端末名やアカウント名など、開発環境に固有の情報が公開用のファイルに残っていないかを調べるツールを公開しています。

- [GitHub Actions ワークフロー](https://github.com/katalalab/.github/blob/main/.github/workflows/instance-data-gate.yml)は、検査スクリプトの自己テストを実行し、成功したら呼び出し元のリポジトリを検査します。
- [検査スクリプト](https://github.com/katalalab/.github/blob/main/scripts/check-no-instance-data.sh)で検出条件を、[自己テスト](https://github.com/katalalab/.github/blob/main/scripts/test-check-no-instance-data.sh)で具体的な検査例を確認できます。

プルリクエストごとに検査するには、次の内容を `.github/workflows/instance-data.yml` に保存します。

```yaml
name: Check instance data
on: pull_request

permissions:
  contents: read

jobs:
  no-instance-data:
    uses: katalalab/.github/.github/workflows/instance-data-gate.yml@main
```

## 公開方針

公開用のリポジトリには、公開できると確認したファイルだけを移します。過去のコミットに機密情報が残る可能性があるため、開発用の非公開リポジトリをそのまま公開することはありません。

自動検査だけでは、すべての機密情報を検出できません。公開の可否は独立した2つのレビューで判断し、検査の例外は対象を限定して差分に残します。
