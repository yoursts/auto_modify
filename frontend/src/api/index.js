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
  getTicket: (ticketId) => api.get(`/tickets/${ticketId}`),

  // 执行结果
  getExecutionResults: (ticketId) => api.get(`/tickets/${ticketId}/execution-results`),
  addExecutionResult: (ticketId, result) => api.post(`/tickets/${ticketId}/execution-results`, result),
  updateExecutionResult: (ticketId, sessionId, updates) => api.put(`/tickets/${ticketId}/execution-results/${sessionId}`, updates),

  // 任务状态查询
  getTaskStatus: (sessionId, mode = 'server') => api.get(`/task-status/${sessionId}?mode=${mode}`),

  // 获取完整回复内容
  getSessionResponse: (sessionId) => api.get(`/session-response/${sessionId}`),

  // 发送附加消息
  sendAppendMessage: (sessionId, message, mode = 'server') => api.post(`/session/${sessionId}/append`, { message, mode }),

  // Prompt 构建
  buildPrompt: (data) => api.post('/build-prompt', data, { timeout: 180000 }),

  // 执行任务（统一接口，通过 mode 参数区分 server/local）
  execute: (data) => api.post('/execute-server', data),

  // 健康检查
  healthCheck: () => api.get('/health'),

  // 任务相关
  getTasks: (params) => api.get('/tasks', { params }),
  getTask: (id) => api.get(`/tasks/${id}`),
  getTaskLogs: (id) => api.get(`/tasks/${id}/logs`),
  deleteTask: (id) => api.delete(`/tasks/${id}`),
  
  // 执行相关
  executeWithTracking: (data) => api.post('/tasks', data),

  // WIMS 相关
  getWimsTask: (taskId) => api.get(`/wims/task/${taskId}`),
  getWimsProject: (projectId) => api.get(`/wims/project/${projectId}`),

  // 工单 Session 管理
  saveTicketSession: (data) => api.post('/ticket-session', data),
  getTicketSession: (ticketId) => api.get(`/ticket-session/${ticketId}`)
}
