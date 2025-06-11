function showSection(sectionId) {
    document.querySelectorAll('main section').forEach(sec => sec.style.display = 'none');
    document.getElementById(sectionId).style.display = 'block';
}

function showSensorInfo(sensor) {
    const info = {
        "温度传感器": "温度传感器可以实时采集环境温度数据，常用于自动通风、智能空调等场景。",
        "湿度传感器": "湿度传感器用于检测空气湿度，广泛应用于农业、仓储等领域。",
        "光照传感器": "光照传感器可感知环境光强，常用于智能照明、温室控制等。",
        "定位模块": "定位模块可获取设备的地理位置信息，适用于车辆导航、人员定位等。"
    };
    document.getElementById('sensor-info').innerText = info[sensor] || '';
}

function runSimulation() {
    document.getElementById('simulation-result').innerText = "模拟运行成功！数据已通过MQTT上传。";
}
// ... 省略部分代码 ...
let currentSensorGame = null;

function startSensorGame() {
    const scenarios = [
        {desc: "你要检测教室里的温度变化，应该选择哪种传感器？", answer: "温度传感器"},
        {desc: "你要监测花盆土壤的湿润程度，应该选择哪种传感器？", answer: "湿度传感器"},
        {desc: "你要让路灯根据天亮自动开关，应该选择哪种传感器？", answer: "光照传感器"},
        {desc: "你要追踪快递包裹的位置，应该选择哪种传感器？", answer: "定位模块"}
    ];
    const idx = Math.floor(Math.random() * scenarios.length);
    currentSensorGame = scenarios[idx];
    document.getElementById('sensor-game-area').innerText = "场景：" + currentSensorGame.desc;
    document.getElementById('sensor-game-feedback').innerText = "";
}

function chooseSensor(sensor) {
    showSensorInfo(sensor);
    if (currentSensorGame) {
        if (sensor === currentSensorGame.answer) {
            document.getElementById('sensor-game-feedback').innerText = "恭喜你，选择正确！";
        } else {
            document.getElementById('sensor-game-feedback').innerText = "选择不对哦，请再试一次！";
        }
    }
}
// ... 省略部分代码 ...