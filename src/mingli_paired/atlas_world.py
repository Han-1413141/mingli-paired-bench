"""World traditions, short-answer knowledge panel. Different source families in dev and test."""
from __future__ import annotations

from datetime import date

from . import atlas_knowledge as kb
from .atlas_build import DATA, LOCK, verify
from .atlas_methods import check, tarot_school
from .views import canonical_hash, read_json, unique_index


HOME = DATA / "atlas/world"
SOURCES = {
    "korea": ("韩国学中央研究院《韩国民族文化大百科事典》당사주，E0013895",
              "https://encykorea.aks.ac.kr/Article/E0013895", "institutional_encyclopedia"),
    "ndl1915": ("无位真人《九星学と人生》，1915 年，第 86–87 页",
                "https://dl.ndl.go.jp/pid/953835/1/55", "library_scan"),
    "ndl1934": ("园田真次郎编《改正方位明鉴》，1934 年，第 8 页",
                "https://dl.ndl.go.jp/pid/1102174/1/10", "library_scan"),
    "nda27": ("日本国立天文台历计算室，二十八宿，二十七宿小节",
              "https://eco.mtk.nao.ac.jp/koyomi/wiki/C6F3BDBDC8ACBDC9.html", "observatory"),
    "ntusuku": ("《宿曜经》卷上，大正藏 T1299，序三九秘宿品第三",
                "https://dlbs.liberal.ntu.edu.tw/FULLTEXT/sutra/T/T21n1299.pdf#page=12", "edition"),
    "jawa": ("日惹王宫，Kalender Jawa Sultan Agungan",
             "https://www.kratonjogja.id/en/ragam/21-kalender-jawa-sultan-agungan/", "royal_institution"),
    "bmkg": ("印度尼西亚气象、气候与地球物理局，Almanak 2024，印页 5–6 及 12–19",
             "https://content.bmkg.go.id/wp-content/uploads/Almanak_2024_web.pdf#page=10", "official_almanac"),
    "maha1": ("Sage Asita，MaHaBote Part One",
              "https://www.sageasita.com/mahabote-part-one.html", "school_definition"),
    "maha2": ("Dirah，Burmese astrology，Mahabote 七曜排法",
              "https://www.dirah.org/mahabote.htm", "school_definition"),
    "biruni": ("比鲁尼，Wright 译，The Book of Instruction，§395、§§436–439",
               "https://www.skyscript.co.uk/pdf/pubs/texts/albiruni/docs/albiruni.pdf#page=49", "facsimile"),
    "datecard": ("The Tarot School，Determining Your Birth Cards",
                 "https://tarotschool.com/BirthCards2.html", "school_definition"),
}
DEVELOPMENT = {"爪哇历", "生日牌"}
PASARAN = "Legi Paing Pon Wage Kliwon".split()
WUKU = ("Sinta|Landep|Wukir|Kurantil|Tolu|Gumbreg|Warigalit|Warigagung|Julungwangi|Sungsang|"
        "Galungan|Kuningan|Langkir|Mandasia|Julung Pujud|Pahang|Kuru Welut|Marakeh|Tambir|Madangkungan|"
        "Maktal|Wuye|Manahil|Prang Bakat|Bala|Wugu|Wayang|Kulawu|Dukut|Watu Gunung").split("|")
NINE_STARS = "一白 二黑 三碧 四绿 五黄 六白 七赤 八白 九紫".split()
DANG_STARS = "天贵 天厄 天权 天破 天奸 天文 天福 天驿 天孤 天刃 天艺 天寿".split()


def fact(topic, source, rule, locator, task, answer, *, mode="table_application", alternatives=()):
    row = kb.fact(topic, source, "world_"+rule, locator, task, answer, mode=mode, alternatives=alternatives)
    check(source in SOURCES and len(row["accepted"]) > 0 and all(row["accepted"]), "Missing witness")
    return row


def korean():
    names = "천귀 천액 천권 천파 천간 천문 천복 천역 천고 천인 천예 천수".split()
    old = "天貴 天厄 天權 天破 天奸 天文 天福 天驛 天孤 天刃 天藝 天壽".split()
    for i, branch in enumerate(kb.BRANCHES):
        yield fact("唐四柱", "korea", "dangsaju_year", "内容，十二星顺序与年支起星法，"+names[i],
                   f"按韩国学中央研究院所录唐四柱，{branch}年从哪一星起初年运？写两字汉字星名。",
                   DANG_STARS[i], alternatives=[old[i]] if old[i] != DANG_STARS[i] else [])
    for term, result in [("初年运", "年"), ("中年运", "月"), ("晚年运", "日"), ("一生运", "时")]:
        yield fact("唐四柱", "korea", "dangsaju_stages", "内容，보는 방법，四段推法",
                   f"韩国唐四柱按出生资料逐段起星。要定{term}，最后一步数到哪一项为止？写年、月、日、时中的一个字。",
                   result, mode="interpretation", alternatives=["時"] if result == "时" else [])
    # Inverse questions ask about transitions in the attested cycle, with no invented biographies.
    for slot, start, end in [(2, "天贵", "天厄"), (5, "天孤", "天贵"), (8, "天文", "天贵"),
                             (10, "天破", "天贵"), (11, "天福", "天奸"), (12, "天刃", "天孤")]:
        check((DANG_STARS.index(end)-DANG_STARS.index(start)) % 12 + 1 == slot, "Reverse count")
        yield fact("唐四柱", "korea", "dangsaju_month", "内容，年星起正月，顺数到生月",
                   f"按韩国唐四柱的十二星顺推法，若年星为{start}，月星为{end}，对应农历几月？不计闰月，填阿拉伯数字。",
                   str(slot), mode="inverse")


def japanese():
    source = "第 87 页，月の九星早繰法，旧列"
    for branches, first, transcription in [
        ("子午卯酉", 8, "876543219876"), ("丑辰未戌", 5, "543219876543"), ("寅巳申亥", 2, "219876543219")]:
        for j, term in enumerate("立春 惊蛰 清明 立夏 芒种 小暑 立秋 白露 寒露 立冬 大雪 小寒".split()):
            index = (first-1-j) % 9
            check(index+1 == int(transcription[j]), "Annual group and reverse rotation disagree")
            answer = NINE_STARS[index]
            aliases = {"二黑":["二黒"], "四绿":["四緑","四綠"], "五黄":["五黃"]}.get(answer, [])
            yield fact("日本九星", "ndl1915", "monthly_ki", source+"，"+branches+"年，"+term,
                       f"查无位真人《九星学与人生》第 87 页月星表的旧历栏。年支为{branches}中的任意一种，从{term}开始的节月配哪一颗星？填两字星名。",
                       answer, alternatives=aliases)
    yield fact("日本九星", "ndl1934", "new_year", "第 8 页，首段",
               "园田真次郎编《改正方位明鉴》以哪个节气的交节时刻分年？写节气名。",
               "立春", mode="interpretation")
    yield fact("日本九星", "ndl1934", "showa_year", "第 8 页，昭和三年一月二十日原例",
               "《改正方位明鉴》举昭和三年一月二十日为例。原书依次列出的年、月、日九星是什么？各写两字，按年月日顺序。",
               "一白,六白,二黑", alternatives=["一白,六白,二黒"], mode="worked_example")
    first = "室奎胃毕参鬼张角氐心斗虚"
    full = "角亢氐房心尾箕斗女虚危室壁奎娄胃昴毕觜参井鬼柳星张翼轸"
    def variant(answer):
        return answer.translate(str.maketrans("毕参张虚娄轸觜", "畢參張虛婁軫觜"))
    for i, name in enumerate(first, 1):
        answer = name+"宿"
        yield fact("宿曜", "nda27", "mansions_start", f"朔日の宿，月序 {i}",
                   f"按日本国立天文台所列旧历二十七宿表，第 {i} 月初一从哪一宿起？写带“宿”字的宿名。",
                   answer, alternatives=[variant(answer)] if variant(answer)!=answer else [])
    for m, d, observed, ref, locator in [
        (2, 5, "毕", "ntusuku", "景风注，二月五日"),
        (8, 15, "娄", "nda27", "八月朔日例"),
        (9, 13, "娄", "nda27", "九月朔日例")]:
        check(full[(full.index(first[m-1])+d-1) % 27] == observed, "Published lunar worked example")
        yield fact("宿曜", ref, "mansions_worked", locator,
                   f"依《宿曜经》系统的二十七宿月日表，旧历 {m} 月 {d} 日值哪一宿？写带“宿”字的宿名。",
                   observed+"宿", alternatives=[variant(observed)+"宿"], mode="worked_example")
    # The source illustrates the whole first sequence for a single two-month, fifth-day example.
    for role, result in zip("命 荣 衰 安 危 成 坏 友 亲".split(), "毕觜参井鬼柳星张翼", strict=True):
        value = result+"宿"
        yield fact("宿曜", "ntusuku", "nine_relations", "第三品，景风注二月五日生人",
                   f"《宿曜经》卷上景风注以二月初五生人为例。第一组九宿中，哪一宿承担“{role}”这一关系？写带“宿”字的宿名。",
                   value, alternatives=[variant(value)] if value != variant(value) else [], mode="worked_example")


def java_calendar():
    for label, aliases, words in [
        ("Saptawara", "Ngahad Senen Selasa Rebo Kemis Jemuwah Setu", "Dite Soma Anggara Buda Respati Sukra Tumpak"),
        ("Pancawara", "Kliwon Legi Pahing Pon Wage", "Kasih Manis Jenar Palguna Cemengan")]:
        for name, alternate in zip(aliases.split(), words.split(), strict=True):
            yield fact("爪哇历", "jawa", "weekday_names", label+"，"+name,
                       f"日惹王宫《Kalender Jawa Sultan Agungan》介绍 {label} 时，{name} 括号内的别称是什么？用该页拉丁字母拼写。",
                       alternate, mode="direct")
    years = "Alip Ehe Jimawal Je Dal Be Wawu Jimakir".split()
    for pos, name in enumerate(years, 1):
        length = 355 if name in ("Ehe","Dal","Jimakir") else 354
        yield fact("爪哇历", "jawa", "windu_years", "Windu 八年次序与长短年，"+name,
                   f"日惹王宫所述的常规 windu 八年周期中，{name} 是第几年、全年多少天？填两个阿拉伯数字。不涉及跨纪的历法订正。",
                   f"{pos},{length}")
    for question, reply in [
        ("一个 windu 内有几个长年？","3"), ("一个 windu 常规八年的总日数是多少？","2835"),
        ("长年末月 Besar 有多少天？","30"), ("按文中的 tumbuk 说法，四个 windu 合多少年？","32")]:
        yield fact("爪哇历", "jawa", "windu_interpretation", "Taun Wuntu、Taun Wastu 与 tumbuk",
                   "按日惹王宫对爪哇历的说明，"+question+"填阿拉伯数字。", reply, mode="rule_application")


def pawukon(table):
    check(len(table) == 30 and {r["wuku"] for r in table} == set(range(1,31)), "Need one of each Wuku")
    for i, row in enumerate(table):
        instant = date.fromisoformat(row["date"])
        offset = (instant - date(2024,1,7)).days
        check(offset // 7 == i and (offset//7+3)%30+1 == row["wuku"] and
              PASARAN[(offset+2)%5] == row["pasaran"], "Almanac and cycle disagree")
        # Do not infer whether a person was born before sunrise. These are printed
        # civil calendar entries only, with the spelling of this edition.
        value = WUKU[row["wuku"]-1]
        yield fact("Pawukon 历序", "bmkg", "almanac_day",
                   f"Almanak 2024 印页 {11+instant.month}，{instant.day} 日行，周名表见印页 5–6",
                   f"按印度尼西亚 BMKG《Almanak 2024》爪哇历表，公历 {instant.isoformat()} 日的 Pasaran 和所属 Wuku 名称是什么？用该版拉丁字母拼写，先日名后周名。",
                   f"{row['pasaran']},{value}")


def burmese():
    numbers = ["土星","太阳","月亮","火星","水星","木星","金星"]
    cycle = ["太阳","水星","土星","火星","金星","月亮","木星"]
    for remainder, lord in enumerate(numbers):
        start = cycle.index(lord)
        names = (cycle+cycle)[start:start+7]
        by_steps = [numbers[(remainder+3*i)%7] for i in range(7)]
        check(names == by_steps, "Independent week and planetary ordering disagree")
        yield fact("缅甸 Mahabote", "maha2", "mahabote_seating",
                   f"步骤 5–6，余数 {remainder}。另核 Sage Asita 第一部分七宫递增法。",
                   f"按 Dirah 的 Mahabote 七曜法，缅历年数除以 7 的余数为 {remainder}。从第一宫开始，依次列出前三宫的星体。用太阳、月亮及中文行星名，水星按日间版本。",
                   ",".join(names[:3]), mode="rule_application")
        yield fact("缅甸 Mahabote", "maha1", "mahabote_reverse",
                   f"Part One，七曜日序和逐宫加三法。另核 Dirah 步骤 5–6，{names[5]}。",
                   f"按 Sage Asita 的 Mahabote 七曜法，若第六宫是{names[5]}，缅历年数除以 7 的余数是多少？取 0 至 6 的整数。水星按日间版本。",
                   str(remainder), mode="inverse")


def persian():
    periods = {"太阳":10, "金星":8, "水星":13, "月亮":9, "土星":11, "木星":12, "火星":7,
               "升交点":3, "降交点":2}
    rings = [list(periods)[:7], "月亮 土星 木星 火星 太阳 金星 水星".split()]
    for day, ring in zip(("昼生", "夜生"), rings, strict=True):
        cursor = 0
        for i, planet in enumerate(ring+["升交点","降交点"], 1):
            stop = cursor + periods[planet]
            yield fact("波斯法达", "biruni", "firdaria_bounds", f"原书摘本印页 48，§§438–439 表，{day}第 {i} 段",
                       f"比鲁尼所录法达表中，{day}的{planet}主限从出生后第几年整开始，到第几年整结束？把出生记为 0。用两个阿拉伯数字写起止年界。",
                       f"{cursor},{stop}", mode="rule_application")
            cursor = stop
        check(cursor == 75, "Total period span")
    # The §436–437 planetary years refer to a different table from the firdaria.
    for planet, low, high in zip("土星 木星 火星 太阳 金星 水星 月亮".split(),
                                [30,12,15,19,8,20,25], [57,79,66,120,82,76,108], strict=True):
        yield fact("波斯法达", "biruni", "planetary_years", f"原书摘本印页 48，§§436–437，{planet}行",
                   f"按 Wright 译比鲁尼的行星年数表，{planet}的 least 与 great 两栏分别是多少年？请区分 great 和 greatest，填两个阿拉伯数字。",
                   f"{low},{high}")
    yield fact("波斯法达", "biruni", "firdaria_subdivision", "§395 与 §§438–439 交点行",
               "比鲁尼的法达表中，一颗行星主持的年限等分为几段？两段交点大限各有几个行星分限？依次写三个整数，按表中升交点、降交点的顺序。", "7,0,0",
               mode="interpretation")


def birthday_cards():
    for example, value, label, expected in [
        ("1950-02-21", "1950 年 2 月 21 日", "两位数示例", "11,2"),
        ("1969-08-20", "1969 年 8 月 20 日", "三位数示例", "17,8")]:
        generated = [str(x["牌号"]) for x in tarot_school(date.fromisoformat(example))["生日牌"]]
        check(",".join(generated) == expected, "The school's worked example disagrees")
        yield fact("生日牌", "datecard", "birth_card_worked", label+"，"+value,
                   f"按 The Tarot School 生日牌规则，{value}的生日牌号是什么？从较大的牌号写到较小的牌号，填阿拉伯数字。",
                   expected, mode="worked_example")
    for value, answer, label in [(103,"13,4","Three-Digit Sums"), (90,"18,9","Single-Digit Sums"),
                                 (30,"12,3","Clarification")]:
        yield fact("生日牌", "datecard", "birth_card_sum", label,
                   f"The Tarot School 的原例里，按月、日、年份前后两段相加得到 {value} 后，生日牌是哪一组？按该校取舍，先写较大牌号，再写较小牌号，填阿拉伯数字。",
                   answer, mode="worked_example")
    yield fact("生日牌", "datecard", "birth_card_exception", "The Exception to the Rule",
               "按 The Tarot School 的生日牌规则，化简到 19 时应保留哪些牌？按牌号从大到小用阿拉伯数字写全。",
               "19,10,1", mode="interpretation")


def make_bank(table):
    bank = [*korean(), *japanese(), *java_calendar(), *pawukon(table), *burmese(), *persian(), *birthday_cards()]
    unique_index(bank, "item_id")
    check(len({r["task"] for r in bank}) == len(bank), "Duplicate prompt")
    check({r["source"] for r in bank} == SOURCES.keys(), "Unreferenced source")
    return bank


def select(bank, split):
    check(split in ("all","dev","test"), "Unrecognized split")
    return [r for r in bank if split == "all" or (r["topic"] in DEVELOPMENT) == (split == "dev")]


def main():
    verify(DATA, read_json(LOCK)["world"])
    bank = make_bank(read_json(HOME/"bmkg-days.json"))
    check(canonical_hash(bank) == read_json(HOME/"manifest.json")["bank_sha256"], "Source mismatch")
    kb.run_cli(bank, select, track="knowledge-world", description=__doc__)


if __name__ == "__main__":
    main()
