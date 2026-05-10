// Local override so the project does not pick up a stray postcss.config.js
// from the user's home directory. Tailwind is wired via the @tailwindcss/vite
// plugin in vite.config.js, so this file intentionally has no plugins.
export default {
  plugins: {},
};
