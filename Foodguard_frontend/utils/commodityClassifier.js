/**
 * Commodity Category Classifier & Formatter for Punjab Sahulat Bazaars & AMIS.
 * Provides client-side fallback classification for 5 canonical categories:
 * - Vegetables
 * - Fruits
 * - Grains
 * - Meat & Eggs
 * - Pulses
 */

export const COMMODITY_CATEGORIES = [
  "All Items",
  "Vegetables",
  "Fruits",
  "Grains",
  "Meat & Eggs",
  "Pulses",
];

export const CANONICAL_CATEGORIES = [
  "Vegetables",
  "Fruits",
  "Grains",
  "Meat & Eggs",
  "Pulses",
];

const MEAT_EGG_REGEX = /\b(chicken|broiler|murghi*|live\s*bird|eggs*|anda|anday|beef|mutton|meat|gosht|fish|machli|bakra|dumba|chhatra|poultry|buffalo|cow)\b|مرغی|برائلر|انڈ[اے]|گوشت|بیف|مٹن|مچھلی|بکرا/i;

const PULSE_REGEX = /\b(da*l|pulse|chana|gram|moong|mash|masoor|lobia|rajma|besan|basin|lentil|beans)\b|دال|چنا|مونگ|ماش|مسور|لوبیا|بیسن|راجما/i;

const VEGETABLE_REGEX = /\b(potato|aloo|onion|piyaz|tomato|tamatar|garlic|lehsan|ginger|adrak|lemon|limon|nimbu|brinjal|eggplant|baingan|cabbage|cauliflower|gobi|okra|lady\s*finger|bhindi|spinach|palak|peas*|matar|carrot|gajar|turnip|shaljam|shalgam|radish|moli|cucumber|kheera|capsicum|shimla|bitter\s*gourd|karela|bottle\s*gourd|lauki|ghiya|kaddu|pumpkin|zucchini|tori|tinda|cocoyam|arvi|arbi|chilli|chili|mirch|coriander|dhaniya|mint|pudina|fenugreek|methi|mongray|saag|mustard\s*greens|beetroot|chukandar|lettuce|salad)\b|آلو|پیاز|ٹماٹر|لہسن|ادرک|لیموں|بینگن|گوبھی|بھنڈی|پالک|مٹر|گاجر|شلجم|مولی|کھیرا|شملہ|کریلا|کدو|گھیا|ٹنڈا|اروی|مرچ|دھنیا|پودینہ|میتھی|مونگرے|ساگ|چکندر/i;

const FRUIT_REGEX = /\b(apple|seb|banana|kela|guava|amrood|mango|aam|kinnow|orange|malta|fruiter|musambi|citrus|mandarin|melon|water\s*melon|kharbooza|tarbooz|garma|sarda|dates*|khajoor|pomegranate|anar|grapes*|angoor|papaya|papita|peach|aroo|adoo|plum|aloo\s*bukhara|apricot|khubani|strawberry|chikoo|pear|nashpati|loquat|lychee|litchi|falsa|phalsa|grapefruit|jamun|shehtoot|anjeer|fig|nariyal|coconut|japani\s*phal|persimmon)\b|سیب|کیلا|امرود|آم|کینو|مالٹا|مسمی|سنگترہ|خربوزہ|تربوز|گرما|سردہ|کھجور|انار|انگور|پپیتا|آڑو|آلو\s*بخارہ|خوبانی|اسٹرابیری|چیکو|ناشپاتی|لوکاٹ|لیچی|فالسہ|جامن|انجیر|ناریل|جاپانی\s*پھل/i;

const GRAIN_REGEX = /\b(wheat|gandum|flour|atta|chakki|maida|suji|semolina|rice|chawal|basmati|irri|sella|kainat|paddy|dhan|maize|corn|makki|barley|jow|jau|millet|bajra|sorghum|jowar|sugar|cheeni|gur|jaggery|shakar|brown\s*sugar|canola|sunflower|sesame|til|mustard\s*seed|rape\s*seed|torya|banola|cotton|fodder|straw|bhoosa|toori)\b|گندم|آٹا|میدہ|سوجی|چاول|باسمتی|اری|سیلا|کائنات|دھان|مکئی|جو|باجرہ|جوار|چینی|گڑ|شکر|کینولا|سورج\s*مکھی|تل|سرسوں|توریا|بنولہ|چارہ|توڑی/i;

/**
 * Classifies an item into one of the 5 canonical categories.
 */
export function classifyCommodity(name, existingCategory = null) {
  if (existingCategory && CANONICAL_CATEGORIES.includes(existingCategory)) {
    return existingCategory;
  }

  if (!name || typeof name !== "string") {
    return existingCategory || "Vegetables";
  }

  const str = name.trim();

  // 1. Meat & Eggs
  if (MEAT_EGG_REGEX.test(str)) {
    return "Meat & Eggs";
  }

  // 2. Pulses
  if (PULSE_REGEX.test(str)) {
    return "Pulses";
  }

  // 3. Vegetables
  if (VEGETABLE_REGEX.test(str)) {
    return "Vegetables";
  }

  // 4. Fruits
  if (FRUIT_REGEX.test(str)) {
    return "Fruits";
  }

  // 5. Grains
  if (GRAIN_REGEX.test(str)) {
    return "Grains";
  }

  return "Vegetables";
}

/**
 * Formats a numeric price into canonical Pakistani currency standard: Rs. XXX.00
 */
export function formatPriceRs(val) {
  if (val === null || val === undefined || isNaN(Number(val)) || Number(val) <= 0) {
    return "Not Quoted";
  }
  const num = Number(val);
  return `Rs. ${num.toFixed(2)}`;
}

/**
 * Formats timestamp string or date to: {Day, DD Month YYYY at hh:mm am/pm}
 */
export function formatLastUpdatedTimestamp(rawDate) {
  try {
    let d = new Date();
    if (rawDate && rawDate !== "Today") {
      const parsed = new Date(rawDate);
      if (!isNaN(parsed.getTime())) {
        d = parsed;
      }
    }

    const days = [
      "Sunday",
      "Monday",
      "Tuesday",
      "Wednesday",
      "Thursday",
      "Friday",
      "Saturday",
    ];
    const months = [
      "January",
      "February",
      "March",
      "April",
      "May",
      "June",
      "July",
      "August",
      "September",
      "October",
      "November",
      "December",
    ];

    const dayName = days[d.getDay()];
    const dateNum = String(d.getDate()).padStart(2, "0");
    const monthName = months[d.getMonth()];
    const year = d.getFullYear();

    let hours = d.getHours();
    const minutes = String(d.getMinutes()).padStart(2, "0");
    const ampm = hours >= 12 ? "pm" : "am";
    hours = hours % 12;
    hours = hours ? hours : 12; // 0 becomes 12
    const strHours = String(hours).padStart(2, "0");

    return `${dayName}, ${dateNum} ${monthName} ${year} at ${strHours}:${minutes} ${ampm}`;
  } catch {
    return "Today at 09:00 am";
  }
}

/**
 * Computes item count badges for each category.
 */
export function computeCategoryCounts(items = []) {
  const counts = {
    "All Items": items.length,
    "Vegetables": 0,
    "Fruits": 0,
    "Grains": 0,
    "Meat & Eggs": 0,
    "Pulses": 0,
  };

  items.forEach((item) => {
    const cat = item.category || classifyCommodity(item.commodity || item.name);
    if (counts[cat] !== undefined) {
      counts[cat] += 1;
    } else {
      counts["Vegetables"] += 1;
    }
  });

  return counts;
}
