<script setup>
import { ref } from 'vue'
import { ElMessage } from 'element-plus'
import axios from 'axios'

const imageUrl = ref('')
const uploadRef = ref(null)
const recognitionResult = ref(null)
const loading = ref(false)

const handleUpload = (uploadFile) => {
  const file = uploadFile.raw; // 从 uploadFile 对象中获取原始文件对象

  if (!file) {
    ElMessage.error('文件不能为空');
    return false;
  }
  
  // 检查文件类型
  const isImage = file.type.startsWith('image/');
  if (!isImage) {
    ElMessage.error('只能上传图片文件!');
    return false;
  }
  
  // 限制文件大小为5MB
  const isLt5M = file.size / 1024 / 1024 < 5
  if (!isLt5M) {
    ElMessage.error('图片大小不能超过5MB!')
    return false
  }
  
  // 显示上传的图片
  imageUrl.value = URL.createObjectURL(file)
  
  // 创建FormData对象用于发送文件
  const formData = new FormData()
  formData.append('image', file)
  
  // 发送请求到后端
  loading.value = true
  axios.post('http://10.52.1.123:3001/recognize', formData)
    .then(response => {
      recognitionResult.value = response.data.result
      ElMessage.success('识别成功')
    })
    .catch(error => {
      console.error('识别失败:', error)
      ElMessage.error('识别失败，请重试')
    })
    .finally(() => {
      loading.value = false
    })
  
  // 阻止默认上传行为
  return false
}

const handleReset = () => {
  imageUrl.value = ''
  recognitionResult.value = null
  if (uploadRef.value) {
    uploadRef.value.clearFiles()
  }
}

// 添加触发上传的方法
const triggerUpload = () => {
  // 模拟点击上传组件
  const uploadElement = document.querySelector('.image-uploader input[type="file"]');
  if (uploadElement) {
    uploadElement.click();
  }
};
</script>

<template>
  <div class="container">
    <h1>图像识别系统</h1>
    
    <el-card class="upload-card">
      <div class="upload-container">
        <div class="upload-wrapper" @click="triggerUpload">
          <el-upload
            ref="uploadRef"
            class="image-uploader"
            action="#"
            :auto-upload="false"
            :show-file-list="false"
            :on-change="handleUpload"
            :limit="1"
          >
            <img v-if="imageUrl" :src="imageUrl" class="preview-image" />
            <el-icon v-else class="upload-icon"><Plus /></el-icon>
          </el-upload>
        </div>
        <div class="upload-text">
          <span v-if="!imageUrl">点击上传图片</span>
          <el-button v-else type="danger" @click="handleReset">重置</el-button>
        </div>
      </div>
    </el-card>
    
    <el-card v-if="recognitionResult" class="result-card">
      <template #header>
        <div class="result-header">
          <span>识别结果</span>
        </div>
      </template>
      <el-table :data="recognitionResult" style="width: 100%">
        <el-table-column prop="keyword" label="关键词" width="180" />
        <el-table-column prop="root" label="分类" width="180" />
        <el-table-column prop="score" label="置信度">
          <template #default="scope">
            <el-progress 
              :percentage="Math.round(scope.row.score * 100)" 
              :format="(p) => p + '%'" 
              :status="scope.row.score > 0.5 ? 'success' : 'warning'"
            />
          </template>
        </el-table-column>
      </el-table>
    </el-card>
    
    <el-backtop :right="20" :bottom="20" />
    
    <!-- 添加技术支持信息 -->
    <div class="support-info">技术支持：大目湾实验学校-郑东旭</div>
  </div>
</template>

<style>
.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', Arial, sans-serif;
}

h1 {
  text-align: center;
  margin-bottom: 30px;
  color: #409EFF;
}

.upload-card {
  margin-bottom: 20px;
}

.upload-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.image-uploader {
  border: 1px dashed #d9d9d9;
  border-radius: 6px;
  cursor: pointer;
  position: relative;
  overflow: hidden;
  width: 300px;
  height: 300px;
  display: flex;
  justify-content: center;
  align-items: center;
}

.image-uploader:hover {
  border-color: #409EFF;
}

.upload-icon {
  font-size: 28px;
  color: #8c939d;
  width: 40px;
  height: 40px;
}

.preview-image {
  width: 100%;
  height: 100%;
  object-fit: contain;
}

/* 删除之前添加的 ::before 伪元素 */
.image-uploader::before {
  content: '';
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  z-index: 1;
}

.upload-text {
  margin-top: 10px;
  color: #606266;
}

.result-card {
  margin-top: 20px;
}

.result-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

/* 添加技术支持信息样式 */
.support-info {
  position: fixed;
  right: 15px;
  bottom: 15px;
  font-size: 12px;
  color: #909399;
  opacity: 0.7;
  padding: 5px;
  z-index: 100;
}
</style>
