import json
from skyfield import almanac
from skyfield.api import load

def format_tt_iso(t):
    """
    SkyfieldのTimeオブジェクトからTT(地球時)のカレンダー日付を取得し、
    ISO 8601形式の文字列に変換するヘルパー関数。
    """
    y, m, d, h, mn, s = t.tt_calendar()
    # 秒は浮動小数点数なのでフォーマットを調整
    return f"{y:04d}-{m:02d}-{d:02d}T{h:02d}:{mn:02d}:{s:06.3f}"

def calculate_lunar_phases():
    # データのロード (DE441が必要)
    eph = load('de441.bsp')
    ts = load.timescale()

    # 対象期間の設定 (0862-02-01 ~ 1685-02-01)
    # 【変更点1】UTC(UT1)ではなく、TT(地球時)で期間を定義します。
    # これにより、地球の自転変動に影響されない均質な物理時間で範囲が決まります。
    t0 = ts.tt(862, 2, 1)
    t1 = ts.tt(1685, 2, 1)

    print("天文計算を開始します（すべての計算はTTベースで行われます）...")

    # 月相計算関数の取得
    f = almanac.moon_phases(eph)
    
    # イベントの検索
    # Skyfieldは内部的にTT(TDB)を使用して天体位置を計算するため、
    # 検索結果の t も物理時間を保持しています。
    t_events, y_events = almanac.find_discrete(t0, t1, f)

    results = []
    current_new_moon = None

    # イベントをループして (新月, 次の満月) のペアを作る
    for time, phase in zip(t_events, y_events):
        
        # 【変更点2】情報をTTとDelta Tに分離して取得
        tt_str = format_tt_iso(time)
        delta_t = time.delta_t # TT - UT1 (秒)

        # データ構造の作成
        phase_data = {
            "tt_iso": tt_str,
            "delta_t_sec": delta_t,
            # 参考用に従来のUT1も計算したい場合は以下のように取得可能ですが、
            # 今回は「あいまいさをなくす」ためTTを主とします。
        }

        # phase 0: New Moon, phase 2: Full Moon
        if phase == 0:
            current_new_moon = phase_data
        elif phase == 2 and current_new_moon is not None:
            results.append({
                "new_moon": current_new_moon,
                "full_moon": phase_data
            })
            current_new_moon = None

    # 結果の保存
    output_path = 'de441.json'
    with open(output_path, 'w', encoding='utf-8') as f_out:
        json.dump(results, f_out, indent=2)

    print(f"計算完了: {len(results)} 組のパッケージを作成しました。")
    print(f"出力ファイル: {output_path}")

if __name__ == "__main__":
    calculate_lunar_phases()