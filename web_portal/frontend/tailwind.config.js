/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          50: '#f0f6fe',
          100: '#ddecfc',
          200: '#c2dffa',
          300: '#98cbf7',
          400: '#67aef2',
          500: '#3b8fe9',
          600: '#2572dc',
          700: '#1d5bc7',
          800: '#1d4ba1',
          900: '#1d4180',
          950: '#162850',
        }
      }
    },
  },
  plugins: [],
}
