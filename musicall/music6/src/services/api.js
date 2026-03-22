import { clearSession, getToken } from './session';

function buildUrl(path, query = {}) {
  const url = new URL(path, window.location.origin);
  Object.entries(query).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      url.searchParams.set(key, value);
    }
  });
  return `${url.pathname}${url.search}`;
}

async function request(path, options = {}) {
  const token = getToken();
  const headers = new Headers(options.headers || {});
  const isFormData = options.body instanceof FormData;

  if (!isFormData && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  const response = await fetch(path, {
    ...options,
    headers
  });

  let payload = null;
  try {
    payload = await response.json();
  } catch (error) {
    payload = null;
  }

  if (!response.ok || !payload?.success) {
    if (response.status === 401) {
      clearSession();
    }
    throw new Error(payload?.message || '请求失败');
  }

  return payload.data;
}

export const authApi = {
  loginStudent(body) {
    return request('/api/auth/student/login', {
      method: 'POST',
      body: JSON.stringify(body)
    });
  },
  loginStaff(body) {
    return request('/api/auth/staff/login', {
      method: 'POST',
      body: JSON.stringify(body)
    });
  },
  loginTeacher(body) {
    return request('/api/auth/teacher/login', {
      method: 'POST',
      body: JSON.stringify(body)
    });
  },
  loginAdmin(body) {
    return request('/api/auth/admin/login', {
      method: 'POST',
      body: JSON.stringify(body)
    });
  }
};

export const adminApi = {
  listTeachers() {
    return request('/api/admin/teachers');
  },
  createTeacher(body) {
    return request('/api/admin/teachers', {
      method: 'POST',
      body: JSON.stringify(body)
    });
  }
};

export const scoreApi = {
  save(body) {
    return request('/api/scores', {
      method: 'POST',
      body: JSON.stringify(body)
    });
  }
};

export const teacherApi = {
  getGradeOverview(query) {
    return request(buildUrl('/api/teacher/reports/grade-overview', query));
  },
  getClassDetail(query) {
    return request(buildUrl('/api/teacher/reports/class-detail', query));
  },
  listSongs() {
    return request('/api/teacher/songs');
  },
  createSong(formData) {
    return request('/api/teacher/songs', {
      method: 'POST',
      body: formData
    });
  },
  updateSong(id, formData) {
    return request(`/api/teacher/songs/${id}`, {
      method: 'PUT',
      body: formData
    });
  },
  updateSongStatus(id, status) {
    return request(`/api/teacher/songs/${id}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status })
    });
  },
  deleteSong(id) {
    return request(`/api/teacher/songs/${id}`, {
      method: 'DELETE'
    });
  }
};

export const publicApi = {
  listPublishedSongs() {
    return request('/api/public/songs');
  }
};
