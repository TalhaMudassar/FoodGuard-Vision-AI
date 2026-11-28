export const PUNJAB_DISTRICTS_AND_CITIES = {
  "Attock": ["Attock", "Hasanabdal", "Hazro"],
  "Bahawalnagar": ["Bahawalnagar", "Chishtian", "Fort Abbas", "Haroonabad", "Minchinabad"],
  "Bahawalpur": ["Bahawalpur", "Ahmadpur East", "Hasilpur", "Khairpur Tamewali", "Yazman"],
  "Bhakkar": ["Bhakkar", "Darya Khan", "Kallurkot", "Mankera"],
  "Chakwal": ["Chakwal", "Choa Saidan Shah", "Talagang"],
  "Chiniot": ["Chiniot", "Bhowana", "Lalian"],
  "Dera Ghazi Khan": ["Dera Ghazi Khan", "Kot Chutta", "Taunsa Sharif"],
  "Faisalabad": ["Faisalabad", "Chak Jhumra", "Jaranwala", "Mamukanjan", "Samundri", "Tandlianwala"],
  "Gujranwala": ["Gujranwala", "Alipur Chatha", "Eminabad", "Ghakhar Mandi", "Kamoke", "Nowshera Virkan", "Qila Didar Singh", "Wazirabad"],
  "Gujrat": ["Gujrat", "Dinga", "Jalalpur Jattan", "Kharian", "Lalamusa", "Sarai Alamgir"],
  "Hafizabad": ["Hafizabad", "Pindi Bhattian", "Sukheke"],
  "Jhang": ["Jhang", "18 Hazari", "Ahmadpur Sial", "Shah Jeewna", "Shorkot"],
  "Jhelum": ["Jhelum", "Dina", "Pind Dadan Khan", "Pinnanwal", "Sohawa"],
  "Kasur": ["Kasur", "Chunian", "Kanganpur", "Khudian Khas", "Kot Radha Kishan", "Pattoki", "Phool Nagar"],
  "Khanewal": ["Khanewal", "Abdul Hakim", "Jahanian", "Kabirwala", "Kacha Khuh", "Mian Channu"],
  "Khushab": ["Khushab", "Jauharabad", "Mitha Tiwana", "Naushera", "Quaidabad"],
  "Lahore": ["Lahore", "Kot Lakhpat", "Lahore (Singhpura)", "Multan Road Lahore", "Raiwind"],
  "Layyah": ["Layyah", "Chowk Azam", "Fatehpur", "Karor Lal Esan"],
  "Lodhran": ["Lodhran", "Dunyapur", "Kahror Pacca"],
  "Mandi Bahauddin": ["Mandi Bahauddin", "Malakwal", "Phalia"],
  "Mianwali": ["Mianwali", "Isa Khel", "Piplan"],
  "Multan": ["Multan", "Jalalpur Pirwala", "Qadirpur Rawan", "Shujabad"],
  "Muzaffargarh": ["Muzaffargarh", "Alipur", "Jatoi", "Kot Addu", "Shehr Sultan"],
  "Nankana Sahib": ["Nankana Sahib", "Sangla Hill", "Shahkot", "Warburton"],
  "Narowal": ["Narowal", "Baddomalhi", "Shakargarh", "Zafarwal"],
  "Okara": ["Okara", "Basirpur", "Depalpur", "Haveli Lakha", "Hujra Shah Muqeem", "Renala Khurd"],
  "Pakpattan": ["Pakpattan", "Arifwala"],
  "Rahim Yar Khan": ["Rahim Yar Khan", "Khanpur", "Liaquatpur", "Sadiqabad"],
  "Rajanpur": ["Rajanpur", "Jampur", "Rojhan"],
  "Rawalpindi": ["Rawalpindi", "Gujar Khan", "Kahuta", "Kallar Syedan", "Kotli Sattian", "Murree", "Taxila"],
  "Sahiwal": ["Sahiwal", "Chichawatni", "Kassowal"],
  "Sargodha": ["Sargodha", "Bhalwal", "Kot Momin", "Phularwan", "Sahiwal (Sargodha)", "Sillanwali"],
  "Sheikhupura": ["Sheikhupura", "Farooqabad", "Ferozewala", "Mananwala", "Muridke", "Narang Mandi", "Safdarabad", "Sharaqpur"],
  "Sialkot": ["Sialkot", "Daska", "Pasrur", "Sambrial"],
  "Toba Tek Singh": ["Toba Tek Singh", "Gojra", "Kamalia", "Pirmahal"],
  "Vehari": ["Vehari", "Burewala", "Mailsi"]
};

export const PUNJAB_DISTRICTS = Object.keys(PUNJAB_DISTRICTS_AND_CITIES);

// Canonical database district naming aliases for AMIS & PSBA backend consistency
export const DISTRICT_API_ALIASES = {
  "Dera Ghazi Khan": "DGKhan",
  "Mandi Bahauddin": "MandiBahaudin",
  "Nankana Sahib": "Nankana Sb.",
  "Rahim Yar Khan": "RahimYarKhan",
  "Toba Tek Singh": "TTSing"
};

export function normalizeDistrictForApi(district) {
  if (!district) return "Lahore";
  return DISTRICT_API_ALIASES[district] || district;
}

export function findDistrictForCity(cityName) {
  if (!cityName) return "Lahore";
  const cleanCity = cityName.trim().toLowerCase();
  
  // Check if cityName itself is a district
  for (const district of PUNJAB_DISTRICTS) {
    if (district.toLowerCase() === cleanCity) {
      return district;
    }
  }

  // Check sub-cities
  for (const [district, cities] of Object.entries(PUNJAB_DISTRICTS_AND_CITIES)) {
    for (const city of cities) {
      if (city.toLowerCase() === cleanCity || cleanCity.includes(city.toLowerCase()) || city.toLowerCase().includes(cleanCity)) {
        return district;
      }
    }
  }

  return "Lahore";
}

export function getCitiesForDistrict(districtName) {
  if (!districtName) return PUNJAB_DISTRICTS_AND_CITIES["Lahore"];
  
  // Direct match
  if (PUNJAB_DISTRICTS_AND_CITIES[districtName]) {
    return PUNJAB_DISTRICTS_AND_CITIES[districtName];
  }

  // Case-insensitive match
  const cleanDist = districtName.trim().toLowerCase();
  for (const [dist, cities] of Object.entries(PUNJAB_DISTRICTS_AND_CITIES)) {
    if (dist.toLowerCase() === cleanDist || dist.toLowerCase().replace(/\s+/g, "") === cleanDist.replace(/\s+/g, "")) {
      return cities;
    }
  }

  return [districtName];
}

export const POPULAR_CITIES = [
  "Lahore", "Faisalabad", "Rawalpindi", "Multan", "Gujranwala",
  "Sialkot", "Bahawalpur", "Sargodha", "Sahiwal", "Jhang",
  "Sheikhupura", "Rahim Yar Khan", "Gujrat", "Kasur"
];

export function slugifyCity(cityName) {
  if (!cityName) return "";
  return cityName
    .toLowerCase()
    .trim()
    .replace(/\s+/g, "-")
    .replace(/[^a-z0-9-]/g, "");
}

export function deslugifyCity(slug) {
  if (!slug) return "Lahore";
  const clean = slug.replace(/-/g, " ").toLowerCase();
  const matched = PUNJAB_DISTRICTS.find(
    (d) => d.toLowerCase() === clean || slugifyCity(d) === slug.toLowerCase()
  );
  if (matched) return matched;
  return clean.replace(/\b\w/g, (char) => char.toUpperCase());
}

