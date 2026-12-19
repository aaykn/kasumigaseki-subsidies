# 補助金 交付先一覧(省庁別)

gBizINFO の「補助金情報」CSV(zip)から、省庁ごとの交付先一覧ページを作ります。

## 公開までの手順(GitHubのWeb画面だけでできます)
1. 新しいリポジトリを作る(Public。名前の例: `kasumigaseki-subsidies`)。
2. このフォルダの `build.py`、`template.html` をアップロードする。
3. `Add file → Create new file` で、名前に `.github/workflows/build.yml` と入力し、`build.yml` の中身を貼る。
4. `Add file → Upload files` で、gBizINFOからダウンロードした zip(`Hojokinjoho_UTF-8_….zip`)を **`data/` フォルダに**入れる。
   - 名前の欄に `data/` を付けてアップロードする(例: ドラッグ後、またはCreate new fileで `data/README.txt` を作ってからそのフォルダを開き、Upload files)。
   - zipは約18MBなので、Webからのアップロード上限(25MB)に収まる。
5. Actions タブ → `build` を選び、`Run workflow` を押す(zipを置いた時点で自動でも動く)。
6. Settings → Pages → Branch を `main` / `/docs` にして Save。
7. 数分後に `https://ユーザー名.github.io/リポジトリ名/` で開く。

## データの更新
新しい zip を `data/` に置く(古い zip は消す)と、自動で作り直されます。

## 仕組み
- `build.py` が zip を読み、省庁(外局は親の省庁にまとめる)×年ごとの小さなJSONを `docs/data/` に作ります。
- 外局のまとめ方は `build.py` の `PARENT` を編集すると変えられます。
- ページ(`template.html`)は、選ばれた省庁・年のJSONだけを読み込みます。
- 交付先ごとの索引も `docs/data/c/` に作ります(法人番号の下2桁で100ファイル)。交付先名を押すと、その交付先が全省庁から受けた交付を一覧します。
- 法人番号は gBizINFO の法人ページへのリンクです。
- 「この条件でCSVをダウンロード」で、いまの絞り込み結果をCSV(Excelで開ける形)で保存できます。

## 注意
- データは政府の公表分の一部で、省庁ごとに最新日が大きく違います。ページ上にも注意書きを出しています。
- 「日付なし」には、証明日が空欄の行が入ります(経済産業省の中小企業庁分など)。
- 金額は元データのままです。1兆円以上の行には「元資料で確認」と表示します。
- gBizINFO の利用規約(再掲載の可否)は、公開前にご自身で確認してください。
