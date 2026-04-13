import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json'
  }
})

// 请求拦截器
api.interceptors.request.use(
  config => {
    console.log(`API Request: ${config.method.toUpperCase()} ${config.url}`)
    return config
  },
  error => {
    return Promise.reject(error)
  }
)

// 响应拦截器
api.interceptors.response.use(
  response => {
    return response.data
  },
  error => {
    console.error('API Error:', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

export default {
  // 用户相关
  getUsers: () => api.get('/users'),
  getUserConfig: (username) => api.get(`/users/${username}/config`),
  updateUserConfig: (username, config) => api.put(`/users/${username}/config`, config),
  deleteUser: (username) => api.delete(`/users/${username}`),

  // 项目相关
  getProjects: () => api.get('/projects'),
  getProjectEngines: (projectId) => api.get(`/projects/${projectId}/engines`),
  addProject: (data) => api.post('/projects', data),
  updateProject: (projectId, data) => api.put(`/projects/${projectId}`, data),
  deleteProject: (projectId) => api.delete(`/projects/${projectId}`),

  // 工单相关
  getTickets: (username) => api.get('/tickets', { params: { user: username } }),

  // 执行结果
  getExecutionResults: (ticketId) => api.get(`/tickets/${ticketId}/execution-results`),
  addExecutionResult: (ticketId, result) => api.post(`/tickets/${ticketId}/execution-results`, result),
  updateExecutionResult: (ticketId, sessionId, updates) => api.put(`/tickets/${ticketId}/execution-results/${sessionId}`, updates),

  // 任务状态查询
  getTaskStatus: (sessionId) => api.get(`/task-status/${sessionId}`),

  // Prompt 构建
  buildPrompt: (data) => api.post('/build-prompt', data),

  // 执行任务
  executeServer: (data) => api.post('/execute-server', data),
  executeLocal: (data) => api.post('/execute-local', data),

  // 健康检查
  healthCheck: () => api.get('/health')
}
