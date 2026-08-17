/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#0b0e14",
        panel: "#131722",
        border: "#232838",
        accent: "#6366f1",
      },
    },
  },
  plugins: [],
};
