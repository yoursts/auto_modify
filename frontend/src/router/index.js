import { createRouter, createWebHistory } from 'vue-router'
import Home from '../views/Home.vue'
import Settings from '../views/Settings.vue'
import OpenCodeEmbed from '../views/OpenCodeEmbed.vue'

const routes = [
  {
    path: '/',
    name: 'Home',
    component: Home
  },
  {
    path: '/settings',
    name: 'Settings',
    component: Settings
  },
  {
    path: '/embed',
    name: 'OpenCodeEmbed',
    component: OpenCodeEmbed
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

export default router