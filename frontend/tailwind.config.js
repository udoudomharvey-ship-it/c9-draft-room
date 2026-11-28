module.exports = {
  content: ["./app/**/*.{ts,tsx}", "./lib/**/*.{ts,tsx}"],
  theme: { extend: {
    colors: { ink: "#0B1322", panel: "#122038", c9: "#1BA7E8", rose: "#F0506E", gold: "#E3B964" },
    fontFamily: { display: ['"Barlow Condensed"', "Impact", "sans-serif"], sans: ["Barlow", "system-ui", "sans-serif"] },
  } },
  plugins: [],
};
