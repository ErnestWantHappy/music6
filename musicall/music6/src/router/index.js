
import { createRouter, createWebHashHistory } from 'vue-router';
import { getRoleHome, getSession } from '../services/session';

function resolveHomePath() {
  const session = getSession();
  if (!session?.role) {
    return '/login';
  }
  return getRoleHome(session.role);
}

const routes = [
  {
    path: '/login',
    name: 'login',
    component: () => import('../views/LoginView.vue'),
    meta: {
      public: true,
      layout: 'plain'
    }
  },
  {
    path: '/tuner',
    name: 'tuner',
    component: () => import('../components/Stage1.vue'),
    meta: {
      requiresAuth: true,
      roles: ['student'],
      layout: 'student'
    }
  },
  {
    path: '/piano',
    name: 'piano',
    component: () => import('../components/Stage2.vue'),
    meta: {
      requiresAuth: true,
      roles: ['student'],
      layout: 'student'
    }
  },
  {
    path: '/game',
    name: 'game',
    component: () => import('../components/Stage3.vue'),
    meta: {
      requiresAuth: true,
      roles: ['student'],
      layout: 'student'
    }
  },
  {
    path: '/teacher',
    name: 'teacher',
    component: () => import('../views/TeacherDashboardView.vue'),
    meta: {
      requiresAuth: true,
      roles: ['teacher'],
      layout: 'plain'
    }
  },
  {
    path: '/admin',
    name: 'admin',
    component: () => import('../views/AdminDashboardView.vue'),
    meta: {
      requiresAuth: true,
      roles: ['admin'],
      layout: 'plain'
    }
  },
  {
    path: '/',
    redirect: () => resolveHomePath(),
  },
];

const router = createRouter({
  history:createWebHashHistory(),
  routes,
});

router.beforeEach((to) => {
  const session = getSession();

  if (to.meta.public) {
    if (session?.role && to.path === '/login') {
      return getRoleHome(session.role);
    }
    return true;
  }

  if (to.meta.requiresAuth && !session?.token) {
    return '/login';
  }

  const roles = to.meta.roles || [];
  if (roles.length > 0 && !roles.includes(session?.role)) {
    return session?.role ? getRoleHome(session.role) : '/login';
  }

  return true;
});

export default router;
