from decimal import Decimal, ROUND_DOWN, ROUND_UP, ROUND_HALF_UP
from warizan_module import warizan

class SolarCorrection:
    # 第13表 24気損益朓朒数 (a, b, c)
    TABLE_13 = {
        "冬至": (Decimal("0"),      Decimal("33.4511"), Decimal("-0.3695")),
        "小寒": (Decimal("449"),    Decimal("28.0389"), Decimal("-0.3606")),
        "大寒": (Decimal("823"),    Decimal("22.6998"), Decimal("-0.3519")),
        "立春": (Decimal("1122"),   Decimal("17.8923"), Decimal("-0.4068")),
        "雨水": (Decimal("1346"),   Decimal("11.7966"), Decimal("-0.3998")),
        "啓蟄": (Decimal("1481"),   Decimal("5.7986"),  Decimal("-0.3998")),
        "春分": (Decimal("1526"),   Decimal("-0.2433"), Decimal("-0.3779")),
        "清明": (Decimal("1481"),   Decimal("-6.1254"), Decimal("-0.3634")),
        "穀雨": (Decimal("1346"),   Decimal("-12.2048"),Decimal("-0.2987")),
        "立夏": (Decimal("1122"),   Decimal("-16.9060"),Decimal("-0.2919")),
        "小満": (Decimal("823"),    Decimal("-21.5362"),Decimal("-0.2854")),
        "芒種": (Decimal("449"),    Decimal("-26.0498"),Decimal("-0.2854")),
        "夏至": (Decimal("0"),      Decimal("-30.3119"),Decimal("0.2854")),
        "小暑": (Decimal("-449"),   Decimal("-25.8126"),Decimal("0.2919")),
        "大暑": (Decimal("-823"),   Decimal("-21.2454"),Decimal("0.2987")),
        "立秋": (Decimal("-1122"),  Decimal("-17.0296"),Decimal("0.3634")),
        "処暑": (Decimal("-1346"),  Decimal("-11.4744"),Decimal("0.3779")),
        "白露": (Decimal("-1481"),  Decimal("-5.6429"), Decimal("0.3779")),
        "秋分": (Decimal("-1526"),  Decimal("0.1432"),  Decimal("0.3998")),
        "寒露": (Decimal("-1481"),  Decimal("6.1488"),  Decimal("0.4068")),
        "霜降": (Decimal("-1346"),  Decimal("12.6336"), Decimal("0.3519")),
        "立冬": (Decimal("-1122"),  Decimal("17.8043"), Decimal("0.3606")),
        "小雪": (Decimal("-823"),   Decimal("23.0590"), Decimal("0.3695")),
        "大雪": (Decimal("-449"),   Decimal("28.4618"), Decimal("0.3695")),
    }

    @classmethod
    def calculate(cls, sekki_name: str, n_days: int, shoyo: Decimal, detail: bool = True):
        """
        :param sekki_name: 二十四節気名
        :param n_days: 節気からの経過日数 (n)
        :param shoyo: 小余 (計算に使用する小数付きの値)
        :param detail: 計算過程を表示するかどうか
        """
        if sekki_name not in cls.TABLE_13:
            print(f"エラー: {sekki_name} は定義されていません。")
            return None

        # 定数取得
        a, b, c = cls.TABLE_13[sekki_name]
        n = Decimal(n_days)
        TOHO = Decimal("8400")

        # ==============================================================================
        # 手順1: 小余の整数化 (切り捨て)
        # ==============================================================================
        # 定義: 小数点以下を切り捨てて整数部のみ採用する
        s_int = int(shoyo) 

        # ==============================================================================
        # 手順2: 損益率 (Rate) の計算
        # ==============================================================================
        # 式: Rate = b + (n * c)
        # 定義: 結果の整数部を採用 (負数でも整数部そのまま。例: -8.7 -> -8)
        rate_calc = b + (n * c)
        rate_int = int(rate_calc) # Pythonのint()は0方向への切り捨て
        
        # 調整量の計算には「整数値」を使用する
        rate_abs = abs(rate_int)

        # ==============================================================================
        # 手順3: 基本となる朓朒数 (Base Value) の計算
        # ==============================================================================
        # 式: Base = a + (n * b) + (0.5 * n * (n-1) * c)
        term1 = a
        term2 = n * b
        term3 = Decimal("0.5") * n * (n - 1) * c
        base_val_full = term1 + term2 + term3
        
        # 定義: 小数点以下切り捨て (絶対値の整数部をとる)
        # ※ 負数の場合でも絶対値の大きさを見るため、abs() してから int() する
        base_magnitude = int(abs(base_val_full))
        
        # 符号判定: マイナスなら「朓 (Hi)」, プラスなら「朒 (Goku)」
        # 画像の例では「朓はマイナス」とあるため、負の値が基本
        if base_val_full != 0:
            # 0でないなら、そのままの正負で判定
            is_hi = base_val_full < 0
        else:
            # # 0の場合は、b の正負に依存（b < 0 なら True = 朓）
            is_hi = b < 0

        # ==============================================================================
        # 手順4: 損益の判定 (Status)
        # ==============================================================================
        # 天保暦等の慣例: bとcの積が正なら「損」、負なら「益」
        # 損(Son): 絶対値を減らす / 益(Eki): 絶対値を増やす
        bc_product = b * c
        if bc_product > 0:
            status = "損"
            op_symbol = "-"
            action = "減らす"
        else:
            status = "益"
            op_symbol = "+"
            action = "増やす"

        # ==============================================================================
        # 手順5: 調整量 (Adjustment) の計算
        # ==============================================================================
        # 式: (損益率の絶対値 * 小余の整数値) / 8400
        # 丸め処理: 余りが4200を超える(>=4200)場合は切り上げ、それ以外は切り捨て
        
        product_val = rate_abs * s_int
        adj_q, adj_r = warizan(product_val, 8400)     # 余り

        # 丸め判定
        # 「切り上げ」＝絶対値が大きい方へ向かう（+1する）
        if adj_r >= 4200:
            adjustment = adj_q + 1
            round_desc = f"余り {adj_r} > 4200 なので切り上げ (+1)"
        else:
            adjustment = adj_q
            round_desc = f"余り {adj_r} < 4200 なので切り捨て (+0)"

        # ==============================================================================
        # 手順6: 最終計算 (Final Application)
        # ==============================================================================
        # 損なら基本値(絶対値)から引く、益なら足す
        if status == "損":
            final_magnitude = base_magnitude - adjustment
        else:
            final_magnitude = base_magnitude + adjustment
            
        # 符号を戻す
        # 元が朓(マイナス)なら、結果もマイナスをつけて返す
        final_val = -final_magnitude if is_hi else final_magnitude
        
        # 表示用ラベル
        sign_label = "朓 (-)" if final_val < 0 else "朒 (+)"

        # ==============================================================================
        # 詳細出力 (試験解答スタイル)
        # ==============================================================================
        if detail:
            print(f"\n{'='*60}")
            print(f"【太陽運動による補正計算（朓朒数）詳細プロセス】")
            print(f"対象: {sekki_name} から {n_days} 日目")
            print(f"{'-'*60}")
            
            print(f"1. 定数と入力値")
            print(f"   定数 a = {a}")
            print(f"   定数 b = {b}")
            print(f"   定数 c = {c}")
            print(f"   入力小余 = {shoyo} ⇒ 整数化(切り捨て) = {s_int}")

            print(f"\n2. 損益率の計算 (Rate Calculation)")
            print(f"   式: Rate = b + (n × c)")
            print(f"   計算: {b} + ({n} × {c}) = {rate_calc}")
            print(f"   整数化(切り捨て): {int(rate_calc)}  (※計算には整数値 {rate_abs} を使用)")

            print(f"\n3. 基本朓朒数の算出 (Base Value Calculation)")
            print(f"   式: Base = a + nb + 0.5n(n-1)c")
            print(f"      = {term1} + {term2:.4f} + {term3:.4f}")
            print(f"      = {base_val_full:.4f}")
            print(f"   整数部(絶対値): {base_magnitude}")
            print(f"   符号判定: {base_val_full:.4f} <= 0 なので 「{'朓 (マイナス)' if is_hi else '朒 (プラス)'}」")

            print(f"\n4. 調整量(差分)の計算 (Adjustment)")
            print(f"   損益判定: b×c = {bc_product:.4f} (>0なら損, <0なら益) ⇒ 「{status}」")
            print(f"   乗算: 損益率(絶対値) {rate_abs} × 小余 {s_int} = {product_val}")
            print(f"   除算: {product_val} ÷ 8400 = {adj_q} ... 余り {adj_r}")
            print(f"   丸め処理: {round_desc}")
            print(f"   決定した調整量 = {adjustment}")

            print(f"\n5. 最終結果の導出 (Final Result)")
            print(f"   計算: 基本値 {base_magnitude} (絶対値) {op_symbol} 調整量 {adjustment} = {final_magnitude}")
            print(f"   符号復元: 元が{'朓' if is_hi else '朒'}なので符号を適用")
            print(f"   >>> 最終補正量: {sign_label} {abs(final_magnitude)}")
            print(f"{'='*60}\n")

        return final_val

if __name__ == "__main__":
    # 画像の事例再現: 小雪 10日目, 小余 2604.250
    # 期待値: 
    #   損益率: 26 (23.059 + 3.695 = 26.754 -> 26)
    #   基本値: -575.78 -> 575
    #   調整量: (26 * 2604) / 8400 = 8余り504 -> 8 (捨て)
    #   結果: 損8なので 575 - 8 = 567 (朓)
    
    print("【テストケース実行】")
    result = SolarCorrection.calculate("小雪", 10, Decimal("2604.250"))
    