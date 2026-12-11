// Batched projection of iztro's natal chart. Only calculation inputs arrive on stdin.
const fs = require("node:fs");
const { astro } = require("iztro");
if (require("iztro/package.json").version !== "2.6.5") {
  throw new Error("iztro 2.6.5 required");
}
const stars = (rows) => rows.map((s) => ({
  星名: s.name, 四化: s.mutagen || "", 亮度: s.brightness || "",
}));
const inputs = JSON.parse(fs.readFileSync(0, "utf8"));
const result = inputs.map(({ item_id, date, hour_index, sex }) => {
  const native = astro.bySolar(date, hour_index, sex, true, "zh-CN");
  const lunar = native.rawDates.lunarDate;
  return {
    item_id,
    lunar_date: [lunar.lunarYear, lunar.lunarMonth, lunar.lunarDay, lunar.isLeap],
    chart: { 五行局: native.fiveElementsClass, 十二宫: native.palaces.map((p) => ({
      宫名: p.name, 宫干支: p.heavenlyStem + p.earthlyBranch, 身宫: p.isBodyPalace,
      主星: stars(p.majorStars), 辅星: stars(p.minorStars), 大限: p.decadal.range,
    })) },
  };
});
process.stdout.write(JSON.stringify(result));
