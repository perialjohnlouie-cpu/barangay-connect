/** @type {import('tailwindcss').Config} */
module.exports = {
  content: [
    "./templates/**/*.html",
    "./accounts/**/*.py",
    "./announcements/**/*.py",
    "./complaints/**/*.py",
    "./finance/**/*.py",
    "./reports/**/*.py",
    "./static/js/**/*.js",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#0C2340',
          light: '#1D3A60',
          dark: '#05101E',
        },
        secondary: {
          DEFAULT: '#8A1525',
          light: '#AB1E32',
          dark: '#5C0C16',
        },
        accent: {
          DEFAULT: '#D1A123',
          light: '#E8B83A',
          dark: '#A37A15',
        },
        'bg-primary': '#F4F6F9',
        'bg-secondary': '#EBF0F5',
        'bg-card': '#FFFFFF',
        'bg-dark': '#0A131F',
        'bg-dark-card': '#142235',
        'text-primary': '#1C2434',
        'text-secondary': '#404E67',
        'text-muted': '#7A8B9E',
        'border-custom': '#D1DCE8',
        'border-light': '#E2EAF2',
        'danger-bg': '#FFEBEE',
        'danger-custom': '#990000',
        'success-bg': '#E8F5E9',
        'success-custom': '#1E5631',
        'info-bg': '#E3F2FD',
        'info-custom': '#0D47A1',
      },
      fontFamily: {
        heading: ['Merriweather', 'Georgia', 'serif'],
        body: ['Inter', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
