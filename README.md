# MID-360の距離別・格子内点数の再現計画

平坦路面で、前方の10 cm四方の格子に1クラウド当たり何点入るかを調べる。主図では、ROS 2 rosbagの実測と一様レイモデルを比較し、近距離の無効点率を考慮すると予測誤差がどれだけ変わるかを示す。

## 参照結果と再現の判定基準

依頼書に記載された照合値では、補正によって全距離のRMSEが **21.80点から4.20点** に下がる。0.50 mでは補正後も実測平均を11.39点上回る。以下は今回の再計算結果ではなく、元の収録データで再現を確認するための値。単位はすべて点。

| 指標 | 実測平均 | 補正前 | 補正後 |
|---|---:|---:|---:|
| 0.30 m | 59.05 | 137.76 | 54.71 |
| 0.50 m | 18.15 | 44.76 | 29.54 |
| 0.70 m | 11.54 | 15.78 | 11.93 |
| RMSE（0.30〜2.20 m） | — | 21.80 | 4.20 |
| RMSE（0.30〜1.00 m） | — | 34.47 | 6.63 |

## 比較条件

- 前方0.30〜2.20 mを0.10 m刻みで調べる。各距離で100クラウドを集計し、0点の観測も平均・中央値・95パーセンタイルに含める。
- 実測には `/livox/lidar` を使う。`/tf_static` と `/tf` から `livox_frame`、`base_link`、`odom` の位置・姿勢の関係を求め、実測とモデルを同じ `odom` 格子に割り当てる。
- 一様レイモデルは平面路面と20,000レイ／クラウドを前提とする。TF、視野角、集計・除外条件は既存実装を維持し、条件を記録する。
- 横軸をLiDARから対象格子までの距離、縦軸を格子内点数とする。実測の3統計量と補正前後の予測を重ね、距離ごとの実測平均に対するRMSEを上表の2区間で求める。0.30 mの注記を含め、図中の数値は入力から計算する。

### 無効点率の補正

補正後点数は **モデル点数 ×（1 − 無効点率）** で求める。下表の間は線形補間する。

| 距離 | 0.15 m以下 | 0.50 m | 1.00 m | 1.20 m以上 |
|---|---:|---:|---:|---:|
| 無効点率 | 80% | 34% | 10% | 0% |

[Liu et al. (2025), Nature Communications 16, 7411, Fig. 7(b)](https://doi.org/10.1038/s41467-025-62801-y) の測定対象は固定視野内の黒い布。路面への適用は参考モデルであり、1.20 mは実装上、無効点率を0にするために設定した補間端点。

## 再現手順と必要な入力

### フォルダ構成

| 保存先 | 内容 |
|---|---|
| `scripts/` | 一様レイモデルの集計・作図スクリプト |
| `data/reference/` | 再描画用の保存済みCSV |
| `data/raw/` | rosbagや走査表などのローカル入力 |
| `figures/uniform/` | [一様レイモデルの参照図](figures/uniform/normal_rosbag_points_model_invalid_adjusted.png) |
| `figures/official/` | [公式走査表版の参照図](figures/official/mid360_invalid_point_model_comparison.png) |
| `results/uniform/` | 再描画・再集計の出力 |
| `results/official/` | 公式走査表版の出力用（実装は未収録） |

### 実行例

このREADMEのあるディレクトリで実行する。日本語表示にはNoto Sans CJK JPを使用する。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python scripts/plot_same_cells_invalid_adjusted.py --summary data/reference/same_cells_invalid_adjusted_summary.csv --output-dir results/uniform/redraw
```

rosbagから集計する場合は、入力例としてコピー済みの `data/raw/normal.zip` を指定する。参照図と同じ収録かは未確認。作図スクリプトの0.3 m注記は参照値に固定されているため、別データでは出力CSVの値を確認する。

```bash
python scripts/compare_mid360_bag_same_cells.py data/raw/normal.zip --frames 100 --cell-size 0.10 --distance-min 0.30 --distance-max 2.20 --output results/uniform/bag
python scripts/plot_same_cells_invalid_adjusted.py --summary results/uniform/bag/summary.csv --output-dir results/uniform/bag
```

### 各処理の詳細

1. **保存済みCSVから再描画** — `plot_same_cells_invalid_adjusted.py` の `--summary` に `same_cells_invalid_adjusted_summary.csv` を指定する。必要列は `target_distance_m`、`observed_mean`、`observed_median`、`observed_p95`、`model_expected_mean`。主図 `normal_rosbag_points_model_invalid_adjusted.png` の生成と上表の数値を表示精度で確認する。
2. **rosbagから再集計** — 平坦路面のROS 2 SQLite3形式のディレクトリ、DB3またはZIPを `compare_mid360_bag_same_cells.py` に渡す。生成した `summary.csv` を手順1の入力にする。中間出力は `cell_counts.csv` と `comparison.png`。別収録ならファイル名と収録条件を記録する。
3. **任意の公式走査表版** — `compare_mid360_official_and_bag_models.py` に `--official-csv` でLivoxの `mid360.csv` を渡し、取得元の固定コミットを記録する。照射角・走査順序と取り付けTFを使い、路面との交点を同じ格子に集計する。`official_csv_mean` に同じ補正を適用し、`observed_mean` と比較する。点数比較だけなら高さ集計は不要。4パネル図には `plot_mid360_invalid_point_model.py` と実験1・2の高さ集計CSVも必要。

## 実装・公開時の確認事項

- Python依存関係はNumPy、pandas、Matplotlib。4パネル図にはSciPy、日本語描画にはNoto Sans CJK JPも用意する。
- READMEには再描画と再集計のコマンドを分けて載せる。コード、依存関係の定義、公開許可のある代表図・集計CSVを公開対象とする。
- 元rosbag、ZIP、ローカル入力、仮想環境、中間出力は公開対象から除外する。検証後は変更ファイル、使用した入力、実行できた範囲を記録する。

元資料は `CODEX_MID360_GRID_POINT_COUNT (1).md`。
