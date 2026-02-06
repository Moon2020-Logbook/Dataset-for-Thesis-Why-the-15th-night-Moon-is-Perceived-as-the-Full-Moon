import sys
from decimal import Decimal
from typing import List

# 既存モジュールのインポート
# ※ 実行ディレクトリに作成済みの .py ファイルがある前提です
try:
    from mean_syzygy_module import get_mean_syzygy, SyzygyEntry
    from solar_correction_module import SolarCorrection
    from lunar_correction_module import LunarCorrection
    from eto_module import calc_eto, EtoResult
except ImportError as e:
    print(f"エラー: 必要なモジュールが見つかりません。\n詳細: {e}")
    sys.exit(1)

class TeisakuCalculator:
    TOHO = 8400  # 統法

    @staticmethod
    def calculate_teisaku(year: int):
        """
        指定された年の経朔リストを取得し、太陽・月の補正を加えて定朔を計算する
        """
        # 1. 経朔 (Mean Syzygy) の取得
        print(f"計算対象年: {year}年 (宣明暦)")
        print("経朔データの生成中...")
        heisaku_list: List[SyzygyEntry] = get_mean_syzygy(year)
        
        results = []

        print(f"\n{'='*120}")
        print(f"【宣明暦 定朔計算表】")
        print(f"{'西暦日付':<10} | {'経朔干支':<6} | {'経朔小余':<8} || {'太陽補正':<8} | {'月補正':<8} | {'補正合計':<8} || {'定朔小余':<8} | {'定朔干支':<6} | {'日付変動'}")
        print(f"{'-'*120}")

        for heisaku in heisaku_list:
            # ---------------------------------------------------------
            # 2. 太陽による補正 (Solar Correction)
            # ---------------------------------------------------------
            # 経朔データに含まれる「直前の節気からの経過」を使用
            # diff_eto.daiyo = 節気からの経過日数
            # diff_eto.shoyo = その小余
            sekki_name = heisaku.prev_sekki_name
            days_since = heisaku.diff_eto.daiyo
            shoyo_since = heisaku.diff_eto.shoyo
            
            # 詳細ログはOFF(False)にして、値だけ取得
            sun_corr = SolarCorrection.calculate(sekki_name, days_since, shoyo_since, detail=False)

            # ---------------------------------------------------------
            # 3. 月による補正 (Lunar Correction)
            # ---------------------------------------------------------
            # 経朔データに含まれる「閏余」を使用
            # LunarCorrection.calculate は (year, junyo) を受け取る
            junyo = heisaku.junyo
            moon_corr = LunarCorrection.calculate(year, junyo, detail=False)

            # ---------------------------------------------------------
            # 4. 定朔の算出 (True Syzygy)
            # ---------------------------------------------------------
            # 式: 定朔 = 経朔 + 太陽補正 + 月補正
            total_corr = sun_corr + moon_corr
            
            # 経朔の総ポイント数 (大余 * 8400 + 小余)
            heisaku_points = Decimal(heisaku.eto_info.daiyo) * Decimal(TeisakuCalculator.TOHO) + heisaku.eto_info.shoyo +504000
            
            # 補正後の総ポイント数
            teisaku_points = heisaku_points + total_corr
            
            # 干支・大小余の再計算
            teisaku_eto_res = calc_eto(teisaku_points)
            
            # ---------------------------------------------------------
            # 5. 結果の整形と判定
            # ---------------------------------------------------------
            # 日付のズレ判定 (大余の変化を見る)
            # 例: 経朔が大余50(甲戌)で、補正で51(乙亥)になったら「翌日」
            diff_day = teisaku_eto_res.daiyo - heisaku.eto_info.daiyo
            
            # 60干支の循環を考慮 (-59 -> 1, 59 -> -1 等)
            if diff_day < -50: diff_day += 60
            if diff_day > 50:  diff_day -= 60
            
            date_shift_str = "-"
            if diff_day > 0:
                date_shift_str = f"+{diff_day}日 (進)"
            elif diff_day < 0:
                date_shift_str = f"{diff_day}日 (退)"

            # 表示用フォーマット
            h_shoyo_str = f"{int(heisaku.eto_info.shoyo)}"
            s_corr_str = f"{sun_corr:+}"
            m_corr_str = f"{moon_corr:+}"
            t_corr_str = f"{total_corr:+}"
            t_shoyo_str = f"{int(teisaku_eto_res.shoyo)}"

            print(f"{heisaku.gregorian_date:<10} | "
                  f"{heisaku.eto_info.eto_name:<4}({heisaku.eto_info.daiyo:>2}) | "
                  f"{h_shoyo_str:>8} || "
                  f"{s_corr_str:>8} | "
                  f"{m_corr_str:>8} | "
                  f"{t_corr_str:>8} || "
                  f"{t_shoyo_str:>8} | "
                  f"{teisaku_eto_res.eto_name:<4}({teisaku_eto_res.daiyo:>2}) | "
                  f"{date_shift_str}"
            )

            results.append({
                "date": heisaku.gregorian_date,
                "heisaku_eto": heisaku.eto_info,
                "teisaku_eto": teisaku_eto_res,
                "sun_corr": sun_corr,
                "moon_corr": moon_corr
            })
        
        print(f"{'-'*120}")
        return results

if __name__ == "__main__":
    # 画像の事例（慶安3年 / 1650年）で実行
    # ※ 1650年のデータには慶安2年11月の天正冬至前後の朔が含まれます
    target_year = 1650
    TeisakuCalculator.calculate_teisaku(target_year)