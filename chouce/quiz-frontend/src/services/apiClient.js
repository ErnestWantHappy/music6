import axios from 'axios'

const apiClient = axios.create({
  // baseURL: 'http://127.0.0.1:5000/', // 本地地址
  // baseURL:'/',//服务器地址
  baseURL:'/api',
  headers: {
    'Content-Type': 'application/json',
  },
})

export default apiClient