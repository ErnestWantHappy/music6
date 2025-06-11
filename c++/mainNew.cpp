#include <iostream>
#include <string>
#include <iomanip>
#include <unordered_map>
#include <vector>

using namespace std;

// 将时、分、秒转换为总秒数
int timeToSeconds(int hour, int minute, int second) {
    return hour * 3600 + minute * 60 + second;
}

// 用于存储驶出车辆记录
struct Record {
    string plate;
    int time;  // 总秒数
};

int main() {

    cout << "欢迎使用校园区间测速系统（校门-停车场）\n";
    cout << "限速20km/h，超速20%黄牌警告，超速50%红牌警告\n\n";
    int n;
    while (true) {
        cout << "请输入车辆数目(1-100): ";
        if (cin >> n) {  // 检查输入是否为数字
            if (n >= 1 && n <= 100) {  // 检查范围
                break;
            } else {
                cout << "错误：请输入1到100之间的数字！" << endl;
            }
        } else {
            // 处理非数字输入
            cout << "错误：输入的不是有效数字！" << endl;
            cin.clear();  // 清除错误状态
            cin.ignore(numeric_limits<streamsize>::max(), '\n');  // 清空输入缓冲区
        }
    }
    
    // 存储进入车辆的信息：车牌号 -> 进入时间（总秒数）
    unordered_map<string, int> entryTimes;
    string plate;
    int h, m, s;
    
    cout << "\n===== 请输入进入车辆的信息 =====" << endl;
    for (int i = 0; i < n; i++) {
        cout << "\n第 " << i+1 << " 辆车" << endl;
        cout << "车牌号: ";
        cin >> plate;
        cout << "进入时间（时 分 秒）：";
        cin >> h >> m >> s;
        int totalSeconds = timeToSeconds(h, m, s);
        entryTimes[plate] = totalSeconds;
    }
    
    // 存储所有驶出车辆的信息
    vector<Record> exitRecords;
    cout << "\n===== 请输入驶出车辆的信息 =====" << endl;
    for (int i = 0; i < n; i++) {
        cout << "\n第 " << i+1 << " 辆车" << endl;
        cout << "车牌号: ";
        cin >> plate;
        cout << "驶出时间（时 分 秒）：";
        cin >> h >> m >> s;
        int totalSeconds = timeToSeconds(h, m, s);
        exitRecords.push_back({plate, totalSeconds});
    }
    
    cout << "\n===== 开始计算测速结果 =====" << endl;
    for (const auto& record : exitRecords) {
        // 查找对应的进入记录
        if (entryTimes.find(record.plate) == entryTimes.end()) {
            cout << "错误：没有找到车牌 " << record.plate << " 的进入记录！" << endl;
            continue;
        }
        
        int entryTime = entryTimes[record.plate];
        if (record.time <= entryTime) {
            cout << "错误：车牌 " << record.plate << " 驶出时间必须大于进入时间！" << endl;
            continue;
        }
        
        int diff = record.time - entryTime;  // 行驶时间（秒）
        double speed = 3600.0 / diff;          // 计算平均速度（km/h），区间距离为1km
        
        cout << "\n车牌号: " << record.plate << endl;
        cout << "行驶时间: " << diff << " 秒" << endl;
        cout << "平均速度: " << speed << " km/h" << endl;
        
        if (speed > 20.0) {
            cout << "结果: 超速！已超过20 km/h 限速。黄牌警告" << endl;
        } else if (speed > 50.0) {
            cout << "结果: 严重超速！已超过50 km/h 限速。红牌警告" << endl;
        } else {
            cout << "结果: 没有超速，速度在20 km/h 限制以内。" << endl;
        }
    }
    system("pause");
    
    return 0;
}
