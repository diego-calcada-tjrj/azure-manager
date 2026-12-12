import { createApp } from 'vue';
import App from './App.vue';
import './styles.css';

try {
  const savedTheme = localStorage.getItem('app-theme');
  if (savedTheme === 'dark' || savedTheme === 'light') document.documentElement.dataset.theme = savedTheme;
} catch {
  // The document's default theme is light when browser storage is unavailable.
}
createApp(App).mount('#app');
