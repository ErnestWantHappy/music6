<template>
    <div class="admin-report-container">
      <el-card class="report-card" shadow="hover">
        <template #header>
          <div class="card-header">
            <h2>学生错题数量报告</h2>
          </div>
        </template>
  
        <el-form :inline="true" @submit.prevent="fetchReport" class="filter-form">
          <el-form-item label="年级">
            <el-select v-model="filters.grade" placeholder="选择年级" clearable @change="fetchReport" class="grade-select">
              <el-option label="三年级" :value="3"></el-option>
              <el-option label="四年级" :value="4"></el-option>
              <el-option label="五年级" :value="5"></el-option>
              <el-option label="六年级" :value="6"></el-option>
              <el-option label="七年级" :value="7"></el-option>
              <el-option label="八年级" :value="8"></el-option>
            </el-select>
          </el-form-item>
          <el-form-item label="班级ID">
            <el-input v-model="filters.class_id" placeholder="例如: 01, 04" clearable @keyup.enter="fetchReport"></el-input>
          </el-form-item>
          <el-form-item>
            <el-button type="primary" @click="fetchReport" :loading="isLoading">查询</el-button>
            <el-button @click="exportToExcel" :loading="isExporting">导出Excel</el-button>
          </el-form-item>
        </el-form>
  
        <el-table :data="reportData" v-loading="isLoading" stripe border style="width: 100%" class="report-table">
          <el-table-column prop="AccountNumber" label="学生账号" sortable></el-table-column>
          <el-table-column prop="StudentName" label="学生姓名" sortable></el-table-column>
          <el-table-column prop="Grade" label="年级" sortable></el-table-column>
          <el-table-column prop="ClassID" label="班级ID" sortable></el-table-column>
          <el-table-column prop="UnresolvedErrorCount" label="未完成错题数" sortable></el-table-column>
        </el-table>
        <el-empty v-if="!isLoading && reportData.length === 0" description="没有符合条件的数据"></el-empty>
  
      </el-card>
    </div>
  </template>
  
  <script setup>
  import { ref, onMounted, reactive } from 'vue';
  import apiClient from '../services/apiClient'; // 确保路径正确
  import { ElMessage, ElForm, ElFormItem, ElSelect, ElOption, ElInput, ElButton, ElTable, ElTableColumn, ElCard, ElEmpty } from 'element-plus';
  
  const reportData = ref([]);
  const isLoading = ref(false);
  const isExporting = ref(false);
  const filters = reactive({
    grade: null, // 或者 ''
    class_id: ''
  });
  
  const fetchReport = async () => {
    isLoading.value = true;
    try {
      // 构建查询参数
      const params = {};
      if (filters.grade !== null && filters.grade !== '') {
        params.grade = filters.grade;
      }
      if (filters.class_id.trim() !== '') {
        params.class_id = filters.class_id.trim();
      }
  
      const response = await apiClient.get('/admin/error_report', { params });
      reportData.value = response.data;
      if (reportData.value.length === 0) {
          ElMessage.info('没有查询到符合条件的数据。');
      }
    } catch (error) {
      console.error('获取错题报告失败:', error);
      ElMessage.error('获取错题报告失败，请检查网络或联系管理员。');
      reportData.value = []; // 出错时清空数据
    } finally {
      isLoading.value = false;
    }
  };
  
  const exportToExcel = async () => {
    isExporting.value = true;
    try {
      const params = {};
      if (filters.grade !== null && filters.grade !== '') {
        params.grade = filters.grade;
      }
      if (filters.class_id.trim() !== '') {
        params.class_id = filters.class_id.trim();
      }
  
      // 请求后端导出Excel的接口
      // 后端会返回文件流，浏览器会自动处理下载
      const response = await apiClient.get('/admin/export_error_report_excel', {
        params,
        responseType: 'blob', // 重要：告诉axios期望接收一个二进制大对象(文件)
      });
  
      // 创建一个隐藏的a标签来触文件下载
      const url = window.URL.createObjectURL(new Blob([response.data]));
      const link = document.createElement('a');
      link.href = url;
      // 从 Content-Disposition 获取文件名，如果后端设置了的话
      // 否则使用默认文件名
      const contentDisposition = response.headers['content-disposition'];
      let fileName = 'error_report.xlsx'; // 默认文件名
      if (contentDisposition) {
          const fileNameMatch = contentDisposition.match(/filename="?(.+)"?/i);
          if (fileNameMatch && fileNameMatch.length === 2)
              fileName = fileNameMatch[1];
      }
      link.setAttribute('download', fileName);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
      window.URL.revokeObjectURL(url); // 释放URL对象
  
    } catch (error) {
      console.error('导出Excel失败:', error);
      ElMessage.error('导出Excel失败，请检查网络或联系管理员。');
    } finally {
      isExporting.value = false;
    }
  };
  
  
  // 组件挂载时自动加载一次报告 (可选，或者让用户手动查询)
  onMounted(() => {
    fetchReport();
  });
  </script>
  
  <style scoped>
  .admin-report-container {
    padding: 20px;
    max-width: 1000px; /* 限制最大宽度，使其居中 */
    margin: 20px auto;
  }
  
  .report-card {
    border-radius: 8px;
  }
  
  .card-header {
    text-align: center;
    font-size: 1.5em;
    font-weight: bold;
    color: #303133;
  }
  .filter-form .grade-select { /* 或者直接 .grade-select 如果没有命名空间冲突 */
  width: 150px; /* 您可以根据需要调整这个宽度值 */
  /* 或者使用 min-width 来确保它至少有某个宽度，但可以更宽 */
  /* min-width: 120px; */
}
  
  .filter-form {
    margin-bottom: 20px;
    padding: 15px;
    background-color: #f9fafc; /* 淡色背景 */
    border-radius: 6px;
    display: flex;
    flex-wrap: wrap; /* 允许换行 */
    gap: 15px; /* 表单项之间的间距 */
    align-items: center; /* 垂直居中对齐 */
  }
  .filter-form .el-form-item {
      margin-bottom: 0; /* 移除 el-form-item 默认的下边距，因为我们用了 gap */
  }
  
  .report-table {
    margin-top: 20px;
  }
  </style>