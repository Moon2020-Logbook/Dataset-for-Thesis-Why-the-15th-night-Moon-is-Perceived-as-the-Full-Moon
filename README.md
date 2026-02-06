# 【データセット】教養卒論: なぜ十五夜月が満月と思われるのか

**論文タイトル:** なぜ十五夜月が満月と思われるのか ―宣明暦と東山連峰にみる認識の起源―

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.18501098.svg)](https://doi.org/10.5281/zenodo.18501098)

本リポジトリは、上記論文で使用したプログラムおよびデータセットです。なお、教養卒論とは、東京科学大学学士3年次に実施される文系教養必修科目の名称です。

## 動作環境

`001_programs` ディレクトリ内にプログラムが格納されています。

* **Python:** 3.14.2
* **必須ライブラリ:**
    * numpy 2.4.1
    * matplotlib 3.10.8
    * pillow 12.1.0
    * opencv-python 4.13.0.90
    * skyfield 1.54
    * scipy 1.17.0
    * pandas 3.0.0

※ `requirements.txt` に記載されている `cupy` 関連のモジュールは必須ではありません。

## 実行手順

`00x_execute_xth` という形式のフォルダが存在します。数字の `1` から順番に実行してください。同じフォルダ内のファイルについては、実行順序は問いません。なお、読み込み元のディレクトリに必要なファイルをコピーすることが必要です。本解析では NASA JPL の DE441 天体暦を用います。DE441 (約3.3GB) がない場合、初期実行時にダウンロードが発生します。

### 001_execute_1st (初期処理)

最初に実行するプログラム群です。

* **conversion.py**
    * 宣明暦データ `senmyo_raw.csv` を解析用フォーマット `senmyo.json` に変換します。
    * 注: 権利関係により `senmyo_raw.csv` は公開していません。
* **de441_moon_phases.py**
    * DE441を用いて月の満ち欠けを計算し、`de441.json` を生成します。
* **lunar_eclipse_senmyo.py**
    * NASAのデータから抽出した `eclipse_extracted.txt` を基に食の最大を計算し、`eclipse_results.txt` を生成します。

### 002_execute_2nd (満月特定)

* **full_moon_dates.py**
    * `senmyo.json` と `de441.json` から満月の暦日ラベルを付与し、`full_moon.json` を生成します。

### 003_execute_3rd (統計・異常値検出)

* **full_moon_date_anomalies.py**
    * 満月が太陰太陽暦の14日21時以前、または17日15時以降に当たるケースを抽出し、`full_moon_date_anomalies.csv` を生成します。
* **histogram.py**
    * 満月の暦日分布を集計し、`full_moon_distribution.csv` (表) と `full_moon_distribution.pdf` (ヒストグラム) を生成します。

### 004_execute_4th (地形・視位置計算)

観測地点として `k` (向月台) と `s` (紫宸殿跡) の2種類のフォルダがありますが、座標と添字が異なるのみです。以下は `s` (紫宸殿跡) についての説明です。

`s` フォルダ内の `00x_execute_xth` を1から順に実行してください。

#### s/001_execute_1st
* **skyline_s.py**
    * 山稜の計算を行い、`skyline_s.csv` と `skyline_s.pdf` を生成します。
    * **重要:** 基盤地図情報ダウンロードサービスより、以下の範囲の10mメッシュ数値標高モデル (XML) をダウンロードし、指定ディレクトリに配置してください（7x7=49区画）。
        * 北緯34度45分00秒～北緯35度20分00秒
        * 東経135度15分00秒～東経136度07分30秒

#### s/002_execute_2nd
山稜データ (`skyline_s.csv`) を読み込み、月の出やビーナスベルト判定を行います。

* **calc_0_s.py**: 宣明暦期間の十四夜月～十七夜月（各10179件）を処理し、`15_ya_s.csv` 等を出力。
* **calc_2026_s.py**: 2026/01/02～2026/01/05の期間を処理。現代の解析なので天体暦 DE440 (約120MB) を用います。DE440 がない場合、初期実行時にダウンロードが発生します。
* **calc_month_08_s.py**: 宣明暦期間の08月（中秋の名月頃）を処理。
* **calc_eclipse.py**: `eclipse_results.txt` を読み込み、解析結果 (`eclipse_analysis_results.csv`) とプロット用データ (`eclipse_s.csv`) を生成。

#### s/003_execute_3rd
日の入り時の月の位置を、山稜を含めて描画します。

* **draw_0_s.py**: 計算結果8ファイルを読み込み、`14_17_s.pdf` を生成。
* **draw_month_08_s.py**: 08月の計算結果を読み込み、`14_17_month_08_s.pdf` を生成。
* **draw_eclipse.py**: `eclipse_s.csv` を読み込み、`eclipse_s.pdf` を生成。

## 005_execute_anytime (独立ツール)

順序に関係なく実行可能です。

* **cropper.py**: 画像の位置合わせとトリミング用ツールです。プライバシーの関係上写真は公開しておりません。
* **delta_t.py**: ΔTの描画を行い、`delta_t.pdf` を生成。
* **geography.py**: 標高地形図 `map.pdf` を生成します。`skyline_s.py` と同様の範囲の10mメッシュデータが必要です。コード内のパスを、xmlファイルが存在する場所に設定してください。
* **moon_altitude_calc_pointed.py**: 指定位置・時刻の月の仰角を計算します (DE440使用)。

## 006_senmyo_calendar (宣明暦関連)

* **modules/**
    * 宣明暦計算モジュール群。`EXPORT.py` を実行すると `log/` に宣明暦データが出力されます。
* **screening/**
    * **screening.py**: `senmyo.json` と `log/` 内のデータを比較し、不一致（CRITICAL/CHECK）を検出します。 `screening_results.txt` を生成します。

    * **senmyo_error.py**: `senmyo.json` と `de441.json` を比較し、朔の時刻の計算誤差を検証します。
