import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '@/stores/auth'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    { path: '/', name: 'home', component: () => import('@/views/HomeView.vue') },
    { path: '/restaurants', name: 'restaurants', component: () => import('@/views/RestaurantsView.vue') },
    {
      path: '/restaurants/:id',
      name: 'restaurant-detail',
      component: () => import('@/views/RestaurantDetailView.vue'),
    },
    { path: '/menu-generator', name: 'menu-generator', component: () => import('@/views/MenuGeneratorView.vue') },
    { path: '/cart', name: 'cart', component: () => import('@/views/CartView.vue') },
    { path: '/checkout', name: 'checkout', component: () => import('@/views/CheckoutView.vue') },
    // Gäste öffnen ihre Bestellung mit dem geheimen Schlüssel im Link (?token=…); das Backend prüft ihn.
    { path: '/orders/:reference', name: 'order', component: () => import('@/views/OrderDetailView.vue') },
    { path: '/favorites', name: 'favorites', component: () => import('@/views/account/FavoritesView.vue') },
    { path: '/login', name: 'login', component: () => import('@/views/LoginView.vue') },
    {
      path: '/account',
      component: () => import('@/views/account/AccountLayout.vue'),
      meta: { requiresAuth: true },
      children: [
        { path: '', name: 'account', component: () => import('@/views/account/ProfileView.vue') },
        { path: 'orders', name: 'account-orders', component: () => import('@/views/account/OrdersView.vue') },
        { path: 'addresses', name: 'account-addresses', component: () => import('@/views/account/AddressesView.vue') },
        { path: 'favorites', name: 'account-favorites', component: () => import('@/views/account/FavoritesView.vue') },
        { path: 'menus', name: 'account-menus', component: () => import('@/views/account/SavedMenusView.vue') },
      ],
    },
    {
      path: '/restaurant',
      name: 'restaurant-dashboard',
      component: () => import('@/views/restaurant/RestaurantDashboard.vue'),
      meta: { requiresAuth: true, roles: ['restaurant', 'admin'] },
    },
    {
      path: '/admin',
      component: () => import('@/views/admin/AdminLayout.vue'),
      meta: { requiresAuth: true, roles: ['admin'] },
      children: [
        { path: '', name: 'admin', component: () => import('@/views/admin/AdminOverview.vue') },
        { path: 'orders', name: 'admin-orders', component: () => import('@/views/admin/AdminOrders.vue') },
        { path: 'restaurants', name: 'admin-restaurants', component: () => import('@/views/admin/AdminRestaurants.vue') },
        { path: 'restaurants/:slug', name: 'admin-restaurant', component: () => import('@/views/admin/AdminRestaurantDetail.vue') },
        { path: 'catalog', name: 'admin-catalog', component: () => import('@/views/admin/AdminCatalog.vue') },
        { path: 'users', name: 'admin-users', component: () => import('@/views/admin/AdminUsers.vue') },
      ],
    },
    { path: '/:pathMatch(.*)*', name: 'not-found', component: () => import('@/views/NotFoundView.vue') },
  ],
  scrollBehavior: (to, _from, saved) => {
    if (saved) return saved
    if (to.hash) return { el: to.hash, top: 120 }
    return { top: 0 }
  },
})

// Geschützte Seiten nur für angemeldete Benutzer. Die eigentliche Absicherung passiert im Backend;
// dieser Guard verbessert nur die Navigation.
router.beforeEach((to) => {
  const auth = useAuthStore()
  if (to.matched.some((r) => r.meta.requiresAuth) && !auth.isLoggedIn) {
    return { path: '/login', query: { redirect: to.fullPath } }
  }
  // Rollenbereiche: Das Backend prüft jede Anfrage selbst; das hier spart nur die leere Seite.
  const roles = to.matched.flatMap((r) => (r.meta.roles as string[] | undefined) ?? [])
  if (roles.length && auth.user && !roles.includes(auth.user.role)) return '/account'
  if (to.path === '/login' && auth.isLoggedIn) return '/account'
})

export default router
