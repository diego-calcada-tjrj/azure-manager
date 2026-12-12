import { createApp } from 'vue';
import App from './App.vue';
import './styles.css';

const savedTheme = localStorage.getItem('app-theme');
if (savedTheme === 'dark' || savedTheme === 'light') document.documentElement.dataset.theme = savedTheme;
createApp(App).mount('#app');
