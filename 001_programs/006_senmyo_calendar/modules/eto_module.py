from decimal import Decimal, ROUND_HALF_UP

class EtoResult:
    # 統法（1日のポイント数）を内部に保持
    TOHO = 8400 
    
    # 60干支の名称
    ETO_LIST = [
        "甲子", "乙丑", "丙寅", "丁卯", "戊辰", "己巳", "庚午", "辛未", "壬申", "癸酉",
        "甲戌", "乙亥", "丙子", "丁丑", "戊寅", "己卯", "庚辰", "辛巳", "壬午", "癸未",
        "甲申", "乙酉", "丙戌", "丁亥", "戊子", "己丑", "庚寅", "辛卯", "壬辰", "癸巳",
        "甲午", "乙未", "丙申", "丁酉", "戊戌", "己亥", "庚子", "辛丑", "壬寅", "癸卯",
        "甲辰", "乙巳", "丙午", "丁未", "戊申", "己酉", "庚戌", "辛亥", "壬子", "癸丑",
        "甲寅", "乙卯", "丙辰", "丁巳", "戊午", "己未", "庚申", "辛酉", "壬戌", "癸亥"
    ]

    def __init__(self, total_points: Decimal):
        """
        外から与えられた変数 (total_points) を 8400 で割り、
        大余と小余（小数点以下3桁固定）を算出する。
        """
        # 通常の余り付き割り算を実行
        q, r = divmod(total_points, self.TOHO)
        
        # 大余：干支番号 (0-59)
        self.daiyo = int(q % 60)
        
        # 小余：小数点以下3桁の Decimal に変換
        self.shoyo = Decimal(r).quantize(Decimal('0.000'), rounding=ROUND_HALF_UP)

    @property
    def eto_name(self) -> str:
        """干支番号から名称を返す"""
        return self.ETO_LIST[self.daiyo]

    def __repr__(self):
        return f"EtoResult(daiyo={self.daiyo}, shoyo={self.shoyo}, eto='{self.eto_name}')"

def calc_eto(points: Decimal) -> EtoResult:
    """外部から呼ばれる計算エントリーポイント"""
    return EtoResult(points)