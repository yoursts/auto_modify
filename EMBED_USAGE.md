# OpenCode 嵌入页面使用说明

## 概述

OpenCode 嵌入页面是一个独立的页面，专门用于集成到第三方系统中。第三方系统可以通过 iframe 或弹框的方式嵌入此页面，实现工单自动修改功能。

## 访问地址

```
http://localhost:5173/embed
```

生产环境请替换为实际域名。

## URL 参数

| 参数名 | 类型 | 必填 | 说明 |
|--------|------|------|------|
| ticket_id | string | 是 | 工单ID |
| title | string | 否 | 工单标题 |
| project_name | string | 否 | 项目名称 |
| project | string | 否 | 项目名称（与 project_name 二选一） |
| content | string | 否 | 工单需求内容 |
| description | string | 否 | 工单需求内容（与 content 二选一） |
| username | string | 否 | 当前用户名 |

## 使用方式

### 1. iframe 嵌入

```html
<iframe
  src="http://localhost:5173/embed?ticket_id=TKT-001&title=印章管理菜单修改&project_name=无锡市滨湖区互联网政务服务平台&content=印章管理菜单新增一个维护字段,印章类型,列表界面进行展示.同时,列表新增操作列印章上传,弹框上传印章,可以上传多个印章&username=张三"
  width="900"
  height="700"
  frameborder="0"
></iframe>
```

### 2. 弹框嵌入

```javascript
function openOpencodeDialog(ticketData) {
  const url = `http://localhost:5173/embed?ticket_id=${ticketData.id}&title=${encodeURIComponent(ticketData.title)}&project_name=${encodeURIComponent(ticketData.projectName)}&content=${encodeURIComponent(ticketData.content)}&username=${encodeURIComponent(ticketData.username)}`;

  window.open(url, '_blank', 'width=900,height=700,scrollbars=yes,resizable=yes');
}

// 使用示例
openOpencodeDialog({
  id: 'TKT-001',
  title: '印章管理菜单修改',
  projectName: '无锡市滨湖区互联网政务服务平台',
  content: '印章管理菜单新增一个维护字段,印章类型,列表界面进行展示',
  username: '张三'
});
```

### 3. 自定义弹框嵌入（Element Plus）

```javascript
import { ElDialog } from 'element-plus';

function openOpencodeDialog(ticketData) {
  const url = `http://localhost:5173/embed?ticket_id=${ticketData.id}&title=${encodeURIComponent(ticketData.title)}&project_name=${encodeURIComponent(ticketData.projectName)}&content=${encodeURIComponent(ticketData.content)}&username=${encodeURIComponent(ticketData.username)}`;

  const dialog = ElDialog({
    title: 'OpenCode 自动修改',
    width: '900px',
    destroyOnClose: true,
    closeOnClickModal: false,
    content: h('iframe', {
      src: url,
      width: '100%',
      height: '600px',
      frameborder: '0'
    })
  });

  dialog.visible = true;
}
```

## 事件通信

嵌入页面会通过 `postMessage` 向父页面发送事件，父页面可以监听这些事件：

### 事件类型

#### 1. opencode-executed

当 OpenCode 任务执行完成时触发。

```javascript
window.addEventListener('message', (event) => {
  if (event.data.type === 'opencode-executed') {
    console.log('任务执行完成:', event.data.data);
    // event.data.data 包含：
    // - session_id: 会话ID
    // - web_url: OpenCode Web URL
    // - mode: 执行模式 (server/local)
  }
});
```

#### 2. opencode-dialog-closed

当弹框关闭时触发。

```javascript
window.addEventListener('message', (event) => {
  if (event.data.type === 'opencode-dialog-closed') {
    console.log('弹框已关闭');
  }
});
```

## 完整示例

### Vue 3 + Element Plus 示例

```vue
<template>
  <el-dialog
    v-model="dialogVisible"
    title="OpenCode 自动修改"
    width="900px"
    :close-on-click-modal="false"
    destroy-on-close
  >
    <iframe
      v-if="dialogVisible"
      :src="embedUrl"
      width="100%"
      height="600px"
      frameborder="0"
    ></iframe>
  </el-dialog>
</template>

<script setup>
import { ref, computed } from 'vue';

const dialogVisible = ref(false);
const currentTicket = ref(null);

const embedUrl = computed(() => {
  if (!currentTicket.value) return '';
  const params = new URLSearchParams({
    ticket_id: currentTicket.value.id,
    title: currentTicket.value.title,
    project_name: currentTicket.value.projectName,
    content: currentTicket.value.content,
    username: currentTicket.value.username
  });
  return `http://localhost:5173/embed?${params.toString()}`;
});

function openOpencodeDialog(ticket) {
  currentTicket.value = ticket;
  dialogVisible.value = true;
}

// 监听嵌入页面的事件
window.addEventListener('message', (event) => {
  if (event.data.type === 'opencode-executed') {
    console.log('任务执行完成:', event.data.data);
  } else if (event.data.type === 'opencode-dialog-closed') {
    dialogVisible.value = false;
  }
});
</script>
```

## 注意事项

1. **参数编码**：所有参数值都应该使用 `encodeURIComponent` 进行 URL 编码
2. **CORS**：如果使用 postMessage 通信，确保目标域名在允许的范围内
3. **尺寸建议**：建议 iframe 宽度至少 900px，高度至少 600px
4. **浏览器兼容**：支持现代浏览器（Chrome、Firefox、Edge、Safari 最新版本）
5. **关闭按钮**：嵌入模式下，弹框右上角的关闭按钮已隐藏，用户需要通过"确认执行"完成操作后，由父页面控制关闭

## 技术支持

如有问题，请联系开发团队。
