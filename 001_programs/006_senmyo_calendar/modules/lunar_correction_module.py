from decimal import Decimal, ROUND_HALF_UP, ROUND_DOWN
from warizan_module import warizan  # 追加
class LunarCorrection:
    # 定数定義
    # 章歳 (1年の長さの係数)
    SHOSAI = Decimal("3068055")
    # 暦周 (近点月の日数 * 8400) = 27.55454... * 8400
    REKISHU = Decimal("231458.19")
    # 暦中日 (暦周の半分)
    REKICHUJITSU = REKISHU / 2  # 115729.095
    # 統法 (1日の単位)
    TOHO = Decimal("8400")

    # 第14表 月による補正 (進: 遠地点→近地点, 退: 近地点→遠地点)
    # 形式: Day: (進損益率, 進朓朒積, 退損益率, 退朓朒積)
    # ※ 7日目と14日目は特殊計算のため、フラグとして扱う
    TABLE_14 = {
        1:  (830, 0,    -830, 0),
        2:  (726, 830,  -726, -830),
        3:  (606, 1556, -598, -1556),
        4:  (471, 2162, -464, -2154),
        5:  (337, 2633, -329, -2618),
        6:  (202, 2970, -195, -2947),
        7:  ("SPECIAL_7", 3172, "SPECIAL_7", -3142),
        8:  (-82, 3218, 82,   -3188),
        9:  (-224, 3136, 225,  -3106),
        10: (-366, 2912, 366,  -2881),
        11: (-509, 2546, 501,  -2515),
        12: (-643, 2037, 628,  -2014),
        13: (-748, 1394, 740,  -1386),
        14: (-646, 646,  646,  -646), # 実際は14日目の特殊計算を使用
    }

    @classmethod
    def calculate(cls, year: int, junyo: Decimal, detail: bool = True):
        """
        月の運動による補正（月朓朒）を計算する
        :param sekinen: 積年 (宣明暦の起算点からの年数)
        :param junyo: 閏余 (その時点の月齢のズレを表す累積値)
        :param detail: 計算過程を表示するかどうか
        """
        
        # --- 手順1: 入暦 (Nyureki) の算出 ---
        # 暦法編 第2章 暦の計算法 (i) 及び method4.jpg, method5.jpg 参照
        # 式: (積年 * 章歳 - 閏余) % 暦周
        sekinen=7070138+year-822
        val_1 = Decimal(sekinen) * cls.SHOSAI
        val_2 = val_1 - junyo
        nyureki_raw = val_2 % cls.REKISHU

        # --- 手順2: 進退の判定 (Advance/Retreat) ---
        # 暦中日 (115729.095) を超えている場合は「退」、以内の場合は「進」
        # 退の場合は、暦中日を引いて、残りを入力値とする
        if nyureki_raw > cls.REKICHUJITSU:
            status = "退" # Retreat (近地点から遠地点へ)
            nyureki_val = nyureki_raw - cls.REKICHUJITSU
            sign_factor = -1 # 退はマイナス傾向（表の値もマイナス）
        else:
            status = "進" # Advance (遠地点から近地点へ)
            nyureki_val = nyureki_raw
            sign_factor = 1 # 進はプラス傾向

        # --- 手順3: 大余・小余への変換 ---
        # 入暦値を統法(8400)で割る
        daiyo = int(nyureki_val // cls.TOHO)
        shoyo = nyureki_val % cls.TOHO
        shoyo =int(shoyo)

        # 表の参照インデックスは (大余 + 1) 日目となる
        # method5.jpg "計算はじめの時、つまり(II)で求めた大余には1を加えておく"
        day_idx = daiyo + 1

        # --- 手順4: 表による補正量の計算 ---
        # 第14表から値を取得
        if day_idx not in cls.TABLE_14:
            # 14日を超えてしまった場合の安全策（理論上は14日目の範囲内）
            day_idx = 14
        
        row_data = cls.TABLE_14[day_idx]
        
        # 進か退かで取得する列を変える
        if status == "進":
            rate = row_data[0] # 損益率
            base_accum = row_data[1] # 朓朒積 (基本値)
        else:
            rate = row_data[2]
            base_accum = row_data[3]

        calc_log = [] # 詳細表示用ログ
        adjustment = Decimal("0")
        
        # 特殊計算処理
        if day_idx == 7:
            # 7日目の特殊計算 (method5.jpg, method6.jpg)
            # 境界値: 7465 (初数), 935 (末数)
            LIMIT_7 = Decimal("7465")
            END_7 = Decimal("935") # 8400 - 7465
            
            RATE_7_INIT = 53
            RATE_7_END = 7

            if shoyo <= LIMIT_7:
                # 初数の範囲
                # 進: +53, 退: -53
                curr_rate = RATE_7_INIT if status == "進" else -RATE_7_INIT
                
                # 式: (小余 * 率) / 7465
                calc_val = (shoyo * curr_rate) / LIMIT_7
                adjustment = calc_val.quantize(Decimal("0"), rounding=ROUND_HALF_UP)
                
                calc_log.append(f"7日目(初数範囲 <= {LIMIT_7}):")
                calc_log.append(f"   ({shoyo} × {curr_rate}) ÷ {LIMIT_7} = {calc_val:.4f} -> {adjustment}")
            else:
                # 末数の範囲 (7465を超えた場合)
                # method6.jpg: "初数の7465より上ならば... 残を末損の7を以て之を乗じて、末数の935を以て之を除す"
                # 進の場合: 符号が変わる (+53 -> -7)
                # 退の場合: 符号が変わる (-53 -> +7)
                
                # まず初数分を満額加算
                base_adj = RATE_7_INIT if status == "進" else -RATE_7_INIT
                
                # 超過分
                diff_shoyo = shoyo - LIMIT_7
                # レートは符号反転
                curr_rate = -RATE_7_END if status == "進" else RATE_7_END
                
                calc_val = (diff_shoyo * curr_rate) / END_7
                extra_adj = calc_val.quantize(Decimal("0"), rounding=ROUND_HALF_UP)
                
                adjustment = base_adj + extra_adj
                
                calc_log.append(f"7日目(末数範囲 > {LIMIT_7}):")
                calc_log.append(f"   基本分: {base_adj}")
                calc_log.append(f"   超過分計算: ({diff_shoyo} × {curr_rate}) ÷ {END_7} = {calc_val:.4f} -> {extra_adj}")
                calc_log.append(f"   合計調整: {base_adj} + {extra_adj} = {adjustment}")

        elif day_idx == 14:
            # 14日目の特殊計算 (method6.jpg)
            # 分母が 6529 になる
            LIMIT_14 = Decimal("6529") # 暦中日の端数部分に近い
            curr_rate = -646 if status == "進" else 646
            
            # 式: (小余 * 率) / 6529
            # ※小余が6529を超えることは理論上ない
            calc_val = (shoyo * curr_rate) / LIMIT_14
            adjustment = calc_val.quantize(Decimal("0"), rounding=ROUND_HALF_UP)
            
            calc_log.append(f"14日目(特殊法数):")
            calc_log.append(f"   ({shoyo} × {curr_rate}) ÷ {LIMIT_14} = {calc_val:.4f} -> {adjustment}")

        else:
            # 通常日 (1-6, 8-13日)
            # 式: (損益率 * 小余) / 8400
            calc_val = (Decimal(rate) * shoyo) / cls.TOHO
            adjustment = calc_val.quantize(Decimal("0"), rounding=ROUND_HALF_UP)
            
            calc_log.append(f"通常計算:")
            calc_log.append(f"   損益率 {rate} × 小余 {shoyo} ÷ 8400")
            calc_log.append(f"   = {calc_val:.4f} -> 整数化: {adjustment}")

        # --- 手順5: 最終補正量の算出 ---
        # 朓朒積(Base) + 調整量(Adjustment)
        final_correction = Decimal(base_accum) + adjustment

        if detail:
            print(f"\n{'='*60}")
            print(f"【月運動による補正計算（月朓朒）詳細プロセス】")
            print(f"入力: 積年={sekinen}, 閏余={junyo}")
            print(f"{'-'*60}")
            
            print(f"1. 入暦 (Nyureki) の算出")
            print(f"   積年 × 章歳 = {sekinen} × {cls.SHOSAI} = {val_1}")
            print(f"   閏余を減ず  = {val_1} - {junyo} = {val_2}")
            print(f"   暦周({cls.REKISHU})で除した余り = {nyureki_raw:.4f}")

            print(f"\n2. 進退の判定と日時変換")
            print(f"   判定: {nyureki_raw:.4f} vs 暦中日({cls.REKICHUJITSU})")
            if status == "退":
                print(f"   結果: 「退」 (暦中日を超えるため、これを引く)")
                print(f"   入暦値: {nyureki_raw:.4f} - {cls.REKICHUJITSU} = {nyureki_val:.4f}")
            else:
                print(f"   結果: 「進」")
                print(f"   入暦値: {nyureki_val:.4f}")
            
            print(f"   大余(Day): {daiyo} -> 表の {day_idx} 日目を参照")
            print(f"   小余(Rem): {shoyo} (整数切り捨て)")

            print(f"\n3. 補正量の計算 (第14表)")
            if isinstance(rate, str):
                print(f"   基本値(積): {base_accum}, レート: 特殊計算")
            else:
                print(f"   基本値(積): {base_accum}, レート: {rate}")
            
            for log in calc_log:
                print(f"   {log}")
            
            print(f"\n4. 最終結果")
            print(f"   基本値 {base_accum} + 調整量 {adjustment} = {final_correction}")
            label = "遅 (プラス)" if final_correction > 0 else "速 (マイナス)"
            print(f"   >>> 月の補正量: {final_correction} ({label})")
            print(f"{'='*60}\n")

        return final_correction

if __name__ == "__main__":

    year = 1650
    junyo = Decimal("158067") 
    
    LunarCorrection.calculate(year, junyo)