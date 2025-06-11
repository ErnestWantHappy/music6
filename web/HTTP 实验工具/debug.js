// 定义一个函数来显示所有头部信息
function showHeaders() {
  // 显示认证头部信息
  showAuthHeaders();
  // 显示常规头部信息
  showHeaderHeaders();
  // 显示参数头部信息
  showParamHeaders();
}

// 定义一个函数来显示或隐藏认证头部信息
function showAuthHeaders() {
  // 如果存在认证输入值，则显示认证部分并隐藏添加认证按钮
  if ($("#authentication").find(".realinputvalue").length > 0) {
    $("#addauthbutton").hide();
    $("#authentication").show();
  } else {
    // 否则，显示添加认证按钮并隐藏认证部分
    $("#addauthbutton").show();
    $("#authentication").hide();
  }
}

// 定义一个函数来显示或隐藏常规头部信息
function showHeaderHeaders() {
  // 如果存在头部输入值，则显示头部部分
  if ($("#allheaders").find(".realinputvalue").length > 0) {
    $("#allheaders").show();
  } else {
    // 否则，隐藏头部部分
    $("#allheaders").hide();
  }
}

// 定义一个函数来显示或隐藏参数头部信息
function showParamHeaders() {
  // 如果存在参数输入值，则显示参数部分
  if ($("#allparameters").find(".realinputvalue").length > 0) {
    $("#allparameters").show();
  } else {
    // 否则，隐藏参数部分
    $("#allparameters").hide();
  }
}

// 当用户离开输入框时，更新实际参数名称
$(".fakeinputname").blur(function() {
  var newparamname = $(this).val(); // 获取新的参数名称
  $(this).parent().parent().parent().parent().find(".realinputvalue").attr("name", newparamname); // 更新实际参数名称
});

// 当点击关闭按钮时，移除对应的元素并重新显示头部信息
$(".close").click(function(e) {
  e.preventDefault(); // 阻止默认事件
  $(this).parent().remove(); // 移除父元素
  showHeaders(); // 重新显示头部信息
});

// 当点击添加认证按钮时，添加新的认证输入并重新显示头部信息
$("#addauthbutton").click(function(e) {
  e.preventDefault(); // 阻止默认事件
  if ($("#authentication").find(".realinputvalue").length == 0) {
    $('.httpauth:first').clone(true).appendTo("#authentication"); // 克隆并添加新的认证输入
  }
  showHeaders(); // 重新显示头部信息
});

// 当点击添加头部按钮时，添加新的头部输入并重新显示头部信息
$("#addheaderbutton").click(function(e) {
  e.preventDefault(); // 阻止默认事件
  $('.httpparameter:first').clone(true).appendTo("#allheaders"); // 克隆并添加新的头部输入
  showHeaders(); // 重新显示头部信息
});

// 当点击添加参数按钮时，添加新的参数输入并重新显示头部信息
$("#addprambutton").click(function(e) {
  e.preventDefault(); // 阻止默认事件
  $('.httpparameter:first').clone(true).appendTo("#allparameters"); // 克隆并添加新的参数输入
  showHeaders(); // 重新显示头部信息
});

// 当点击添加文件按钮时，添加新的文件输入并重新显示头部信息
$("#addfilebutton").click(function(e) {
  e.preventDefault(); // 阻止默认事件
  $('.httpfile:first').clone(true).appendTo("#allparameters"); // 克隆并添加新的文件输入
  showHeaders(); // 重新显示头部信息
});

// 定义一个函数来发送 AJAX 请求
function postWithAjax(myajax) {
  myajax = myajax || {}; // 初始化 AJAX 请求对象
  myajax.url = $("#urlvalue").val(); // 设置请求 URL
  myajax.type = $("#httpmethod").val(); // 设置请求方法
  if (checkForAuth()) {
    myajax.username = $("#authentication input:first").val(); // 设置用户名
    myajax.password = $("#authentication input").eq(1).val(); // 设置密码
  }
  myajax.complete = function(jqXHR) {
    $("#statuspre").text("HTTP " + jqXHR.status + " " + jqXHR.statusText); // 显示状态信息
    if (jqXHR.status == 0) {
      httpZeroError(); // 处理 HTTP 0 错误
    } else if (jqXHR.status >= 200 && jqXHR.status < 300) {
      $("#statuspre").addClass("alert-success"); // 成功状态
    } else if (jqXHR.status >= 400) {
      $("#statuspre").addClass("alert-error"); // 客户端错误
    } else {
      $("#statuspre").addClass("alert-warning"); // 服务器错误
    }
    $("#outputpre").text(jqXHR.responseText); // 显示响应文本
    $("#headerpre").text(jqXHR.getAllResponseHeaders()); // 显示响应头部
  }

  if (jQuery.isEmptyObject(myajax.data)) {
    myajax.contentType = 'application/x-www-form-urlencoded'; // 设置内容类型
  }

  $("#outputframe").hide(); // 隐藏输出框架
  $("#outputpre").empty(); // 清空输出预览
  $("#headerpre").empty(); // 清空头部预览
  $("#outputframe").attr("src", ""); // 清空输出框架源
  $("#ajaxoutput").show(); // 显示 AJAX 输出部分
  $("#statuspre").text("0"); // 初始化状态信息
  $("#statuspre").removeClass("alert-success"); // 移除成功样式
  $("#statuspre").removeClass("alert-error"); // 移除错误样式
  $("#statuspre").removeClass("alert-warning"); // 移除警告样式

  $('#ajaxspinner').show(); // 显示加载动画
  var req = $.ajax(myajax).always(function(){
    $('#ajaxspinner').hide(); // 隐藏加载动画
  });
}

// 当点击提交按钮时，发送 AJAX 请求
$("#submitajax").click(function(e) {
  e.preventDefault(); // 阻止默认事件
  if(checkForFiles()){
    postWithAjax({
      headers: createHeaderData(), // 创建头部数据
      data : createMultipart(), // 创建多部分数据
      cache: false, // 禁用缓存
      contentType: false, // 不设置内容类型
      processData: false  // 不处理数据
    });
  } else {
    postWithAjax({
      headers : createHeaderData(), // 创建头部数据
      data : createUrlData() // 创建 URL 数据
    });    
  }
});

// 检查是否存在文件输入
function checkForFiles() {
  return $("#paramform").find(".input-file").length > 0;
}

// 检查是否存在认证输入
function checkForAuth() {
  return $("#paramform").find("input[type=password]").length > 0;
}

// 创建 URL 数据
function createUrlData(){
  var mydata = {}; // 初始化数据对象
  var parameters = $("#allparameters").find(".realinputvalue"); // 获取所有参数输入
  for (i = 0; i < parameters.length; i++) {
    name = $(parameters).eq(i).attr("name"); // 获取参数名称
    if (name == undefined || name == "undefined") {
      continue; // 跳过无效名称
    }
    value = $(parameters).eq(i).val(); // 获取参数值
    mydata[name] = value; // 添加到数据对象
  }
  return mydata; // 返回数据对象
}

// 创建多部分数据
function createMultipart(){
  var data = new FormData(); // 创建 FormData 对象
  
  // 添加参数
  var parameters = $("#allparameters").find(".realinputvalue"); // 获取所有参数输入
  for (i = 0; i < parameters.length; i++) {
    name = $(parameters).eq(i).attr("name"); // 获取参数名称
    if (name == undefined || name == "undefined") {
      continue; // 跳过无效名称
    }
    if(parameters[i].files){
      data.append(name, parameters[i].files[0]); // 添加文件
    } else {
      data.append(name, $(parameters).eq(i).val()); // 添加普通参数
    }
  }
  return data; // 返回 FormData 对象
}

// 创建头部数据
function createHeaderData(){
  var mydata = {}; // 初始化数据对象
  var parameters = $("#allheaders").find(".realinputvalue"); // 获取所有头部输入
  for (i = 0; i < parameters.length; i++) {
    name = $(parameters).eq(i).attr("name"); // 获取头部名称
    if (name == undefined || name == "undefined") {
      continue; // 跳过无效名称
    }
    value = $(parameters).eq(i).val(); // 获取头部值
    mydata[name] = value; // 添加到数据对象
  }
  return mydata; // 返回数据对象
}

// 处理 HTTP 0 错误
function httpZeroError() {
  $("#errordiv").append('<div class="alert alert-error"> <a class="close" data-dismiss="alert">&times;</a> <strong>Oh no!</strong> Javascript returned an HTTP 0 error. One common reason this might happen is that you requested a cross-domain resource from a server that did not include the appropriate CORS headers in the response. Better open up your Firebug...</div>'); // 显示错误提示
}