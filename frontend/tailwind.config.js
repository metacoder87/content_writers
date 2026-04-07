/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      boxShadow: {
        panel: "0 18px 50px rgba(33, 38, 48, 0.08)"
      }
    }
  },
  plugins: []
};
