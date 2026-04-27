/**
 * OpenCode Embed SDK
 * 用于第三方系统集成 OpenCode 嵌入页面
 */

class OpenCodeEmbed {
  constructor(options = {}) {
    this.baseUrl = options.baseUrl || 'http://localhost:5173';
    this.embedPath = options.embedPath || '/embed';
    this.eventListeners = {};
  }

  /**
   * 构建嵌入页面 URL
   * @param {Object} ticket - 工单信息
   * @param {string} ticket.id - 工单ID（必填）
   * @param {string} ticket.title - 工单标题
   * @param {string} ticket.project_name - 项目名称
   * @param {string} ticket.content - 工单内容
   * @param {string} ticket.username - 用户名
   * @returns {string} 嵌入页面 URL
   */
  buildUrl(ticket) {
    if (!ticket.id) {
      throw new Error('工单ID (ticket.id) 是必填项');
    }

    const params = new URLSearchParams();
    params.append('ticket_id', ticket.id);

    if (ticket.title) {
      params.append('title', ticket.title);
    }
    if (ticket.project_name) {
      params.append('project_name', ticket.project_name);
    }
    if (ticket.content) {
      params.append('content', ticket.content);
    }
    if (ticket.username) {
      params.append('username', ticket.username);
    }

    return `${this.baseUrl}${this.embedPath}?${params.toString()}`;
  }

  /**
   * 通过 iframe 嵌入
   * @param {Object} ticket - 工单信息
   * @param {Object} options - 配置选项
   * @param {string} options.container - 容器元素ID或DOM元素
   * @param {number} options.width - iframe宽度（默认100%）
   * @param {number} options.height - iframe高度（默认700）
   * @param {Function} options.onExecuted - 执行完成回调
   * @param {Function} options.onClosed - 弹框关闭回调
   * @returns {HTMLIFrameElement} iframe元素
   */
  embedByIframe(ticket, options = {}) {
    const url = this.buildUrl(ticket);
    const container = typeof options.container === 'string'
      ? document.getElementById(options.container)
      : options.container;

    if (!container) {
      throw new Error('容器元素不存在');
    }

    const iframe = document.createElement('iframe');
    iframe.src = url;
    iframe.style.width = options.width || '100%';
    iframe.style.height = (options.height || 700) + 'px';
    iframe.style.border = 'none';
    iframe.style.borderRadius = '4px';

    container.innerHTML = '';
    container.appendChild(iframe);

    // 注册事件监听
    if (options.onExecuted || options.onClosed) {
      this.registerEvents(options.onExecuted, options.onClosed);
    }

    return iframe;
  }

  /**
   * 通过新窗口打开
   * @param {Object} ticket - 工单信息
   * @param {Object} options - 配置选项
   * @param {number} options.width - 窗口宽度（默认900）
   * @param {number} options.height - 窗口高度（默认700）
   * @param {Function} options.onExecuted - 执行完成回调
   * @param {Function} options.onClosed - 弹框关闭回调
   * @returns {Window} 新窗口对象
   */
  openInWindow(ticket, options = {}) {
    const url = this.buildUrl(ticket);
    const width = options.width || 900;
    const height = options.height || 700;
    const left = (window.screen.width - width) / 2;
    const top = (window.screen.height - height) / 2;

    const features = [
      `width=${width}`,
      `height=${height}`,
      `left=${left}`,
      `top=${top}`,
      'scrollbars=yes',
      'resizable=yes'
    ].join(',');

    const newWindow = window.open(url, '_blank', features);

    // 注册事件监听
    if (options.onExecuted || options.onClosed) {
      this.registerEvents(options.onExecuted, options.onClosed);
    }

    return newWindow;
  }

  /**
   * 通过 Element Plus Dialog 打开（需要 Element Plus 环境）
   * @param {Object} ticket - 工单信息
   * @param {Object} options - 配置选项
   * @param {number} options.width - 弹框宽度（默认900）
   * @param {number} options.height - iframe高度（默认600）
   * @param {Function} options.onExecuted - 执行完成回调
   * @param {Function} options.onClosed - 弹框关闭回调
   * @returns {Object} Dialog 实例
   */
  openInDialog(ticket, options = {}) {
    if (typeof Element === 'undefined' || !ElDialog) {
      throw new Error('Element Plus 环境不可用，请先引入 Element Plus');
    }

    const url = this.buildUrl(ticket);
    const width = options.width || '900px';
    const height = options.height || 600;

    const dialog = ElDialog({
      title: 'OpenCode 自动修改',
      width: width,
      destroyOnClose: true,
      closeOnClickModal: false,
      content: h('iframe', {
        src: url,
        width: '100%',
        height: height + 'px',
        frameborder: '0',
        style: { border: 'none', borderRadius: '4px' }
      })
    });

    dialog.visible = true;

    // 注册事件监听
    if (options.onExecuted || options.onClosed) {
      this.registerEvents(options.onExecuted, options.onClosed);
    }

    return dialog;
  }

  /**
   * 注册事件监听器
   * @param {Function} onExecuted - 执行完成回调
   * @param {Function} onClosed - 弹框关闭回调
   */
  registerEvents(onExecuted, onClosed) {
    const handler = (event) => {
      if (event.data.type === 'opencode-executed' && onExecuted) {
        onExecuted(event.data.data);
      } else if (event.data.type === 'opencode-dialog-closed' && onClosed) {
        onClosed();
      }
    };

    window.addEventListener('message', handler);

    // 保存处理器引用，方便后续移除
    this.eventListeners[Date.now()] = handler;
  }

  /**
   * 移除所有事件监听器
   */
  removeAllListeners() {
    Object.values(this.eventListeners).forEach(handler => {
      window.removeEventListener('message', handler);
    });
    this.eventListeners = {};
  }

  /**
   * 销毁 SDK 实例
   */
  destroy() {
    this.removeAllListeners();
  }
}

// 导出为全局变量（浏览器环境）
if (typeof window !== 'undefined') {
  window.OpenCodeEmbed = OpenCodeEmbed;
}

// 导出为 ES 模块
export default OpenCodeEmbed;
