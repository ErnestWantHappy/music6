using System;
using System.Collections.Generic;
using System.ComponentModel;
using System.Data;
using System.Drawing;
using System.Linq;
using System.Text;
using System.Threading.Tasks;
using System.Windows.Forms;

using SharpPcap;
using SharpPcap.LibPcap;
using SharpPcap.AirPcap;
using SharpPcap.WinPcap;
using PacketDotNet;
using System.Net;
using System.Text.RegularExpressions;
using System.Reflection.Emit;
using System.Threading;

namespace SharpPcapZB
{
    public partial class frm_main : Form
    {
        private bool bCapture;
        
        delegate void HandleInterfaceUpdateDelegate(string strText);
        private HandleInterfaceUpdateDelegate interfaceUpdateHandleCapture;
        private HandleInterfaceUpdateDelegate interfaceUpdateHandleCapture_o;
        private HandleInterfaceUpdateDelegate interfaceUpdateHandleCapture_o_response;
        private string ipaddress = "";
        public frm_main()
        {
            InitializeComponent();
            bCapture = false;
            interfaceUpdateHandleCapture = new HandleInterfaceUpdateDelegate(UpdateTextCaptureBox);
            interfaceUpdateHandleCapture_o = new HandleInterfaceUpdateDelegate(UpdateTextCaptureBox_o);
            interfaceUpdateHandleCapture_o_response = new HandleInterfaceUpdateDelegate(UpdateTextCaptureBox_o_response);
            PopulateEncodingComboBox();//加载编码

        }

        private void Form1_Load(object sender, EventArgs e)
        {
            DisplayAdapterMsg();
            if (comboAdapterNameBox.Items.Count > 0)
            {
                comboAdapterNameBox.SelectedIndex = 0;//默认选中第一张网卡
            }
           
        }
        private void PopulateEncodingComboBox()
        {
            //// 清除ComboBox中现有的项（如果有的话）
            //comboBoxEncodings.Items.Clear();
            //// 设置DropDownStyle为DropDownList，用户只能从下拉列表中选择项
            //comboBoxEncodings.DropDownStyle = ComboBoxStyle.DropDownList;
            //// 设置自动完成模式为Append，这意味着输入的文本将作为前缀来匹配项
            //comboBoxEncodings.AutoCompleteMode = AutoCompleteMode.Append;

            //// 设置自动完成源为ListItems，表示从ComboBox的项中进行匹配
            //comboBoxEncodings.AutoCompleteSource = AutoCompleteSource.ListItems;
            //// 获取所有编码方式的数组
            //EncodingInfo[] encodings = Encoding.GetEncodings();
            //// 使用LINQ查询对编码方式的名字进行排序
            //var sortedEncodings = encodings
            //    .OrderBy(e => e.Name) // 按照名字进行字母排序
            //    .Select(e => e.Name); // 只选择名字
            //                          // 获取所有编码方式的数组


            //// 将排序后的编码方式名字添加到ComboBox中
            //comboBoxEncodings.DataSource = sortedEncodings.ToList();


            //// 查找"Utf-8"在列表中的位置并设置为默认选项
            //int utf8Index = comboBoxEncodings.Items.IndexOf("utf-8");
            //if (utf8Index != -1) // 如果找到了"Utf-8"
            //{
            //    comboBoxEncodings.SelectedIndex = utf8Index; // 设置默认选项为"Utf-8"
            //}

            //// 遍历编码方式数组，并将每个编码的名字添加到ComboBox中
            ////foreach (EncodingInfo encoding in encodings)
            ////{

            ////    comboBoxEncodings.Items.Add(encoding.Name);
            //// }
        }
        //网卡
        private void DisplayAdapterMsg()
        {
            string ver = SharpPcap.Version.VersionString;
            String strVer = "";
            strVer += string.Format("SharpPcap {0}, Example1.jxjtest\r\n", ver);
            //this.textMsg.Text = 
            //Console.WriteLine("SharpPcap {0}, Example1.IfList.cs", ver);

            // Retrieve the device list
            var devices = CaptureDeviceList.Instance;

            // If no devices were found print an error
            if (devices.Count < 1)
            {
                strVer = string.Format("No devices were found on this machine");
                MessageBox.Show(strVer);
                // Console.WriteLine("No devices were found on this machine");
                return;
            }
            strVer += string.Format("\nThe following devices are available on this machine:\r\n");
            strVer += string.Format("\n----------------------------------------------------\r\n");
            //Console.WriteLine("\nThe following devices are available on this machine:");
            //Console.WriteLine("----------------------------------------------------\n");

            /* Scan the list printing every entry */
            foreach (var dev in devices)
            {
                strVer += string.Format("{0}\r\n\r\n", dev.ToString());
                
                comboAdapterNameBox.Items.Add(dev.Description);
            }
            //this.textMsgBox.Text = strVer;

        }
            
        private void btnOpenDev_Click(object sender, EventArgs e)
        {
            try
            {
                var devices = CaptureDeviceList.Instance;
                var device = devices[comboAdapterNameBox.SelectedIndex];
                //var device = devices[3];
                if (!bCapture)
                {
                    if (ipordomaintxt.Text == "")
                    {
                        MessageBox.Show("请输入域名或者IP");
                        return;
                    }
                    bool isIPv4 = Regex.IsMatch(ipordomaintxt.Text, @"^((25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)$");
                    if (!isIPv4)
                    {
                        string hostName = ipordomaintxt.Text; // 替换为你想解析的域名
                        IPHostEntry hostEntry = Dns.GetHostEntry(hostName);
                        IPAddress[] addresses = hostEntry.AddressList;
                        ipordomaintxt.Text = addresses[0].ToString();
                    }
                    // Register our handler function to the 'packet arrival' event
                    device.OnPacketArrival += new PacketArrivalEventHandler(device_OnPacketArrival);
                    // Open the device for capturing
                    int readTimeoutMilliseconds = 1000;
                    if (device is WinPcapDevice)
                    {

                        var winPcap = device as WinPcapDevice;
                        winPcap.Open(SharpPcap.WinPcap.OpenFlags.DataTransferUdp | SharpPcap.WinPcap.OpenFlags.NoCaptureLocal, readTimeoutMilliseconds);
                    }
                    else
                    {
                        MessageBox.Show("unknown");
                        throw new System.InvalidOperationException("unknown device type of " + device.GetType().ToString());
                    }
                    //MessageBox.Show("打开设备，准备开始捕获数据包");
                    // Start the capturing process
                    device.StartCapture();
                    bCapture = true;
                    this.btnOpenDev.Text = "停止抓包";
                }
                else
                {

                    device.StopCapture();
                    device.Close();
                    //MessageBox.Show("关闭设备，停止捕获数据包");
                    bCapture = false;
                    this.btnOpenDev.Text = "启动抓包";
                }
            }
            catch (Exception ex) {
                MessageBox.Show(ex.ToString());
            }

            // Wait for 'Enter' from the user.
            //Console.ReadLine();

            // Stop the capturing process
            //device.StopCapture();

            //Console.WriteLine("-- Capture stopped.");

            // Print out the device statistics
            //Console.WriteLine(device.Statistics.ToString());

            // Close the pcap device
            //device.Close();
        }
        /// <summary>
        /// Prints the time and length of each received packet
        /// </summary>
        private void device_OnPacketArrival(object sender, CaptureEventArgs e)
        {
            var packet = Packet.ParsePacket(e.Packet.LinkLayerType, e.Packet.Data);
            var tcpPacket = TcpPacket.GetEncapsulated(packet);
            var ipv4Packet = IPv4Packet.GetEncapsulated(packet); 
           // var smtpPacket = smtpPacket.GetEncapsulated(packet);
            if (tcpPacket != null)
            {
                byte[] payload = tcpPacket.PayloadData;
                string payloadString = Encoding.UTF8.GetString(payload);

                string strCaptureData1 = "";
                string strCaptureData2 = "";
                if ((tcpPacket.DestinationPort.ToString() == "80" || tcpPacket.DestinationPort.ToString() == "443") && ipv4Packet.DestinationAddress.ToString() == ipordomaintxt.Text)
                {
                    if (payloadString.Trim() != ""&& tcpPacket.Ack && tcpPacket.Psh)
                    {
                        payloadString = payloadString.Replace("POST", "请求方法：POST");
                        payloadString = payloadString.Replace("GET", "请求方法：GET");
                        payloadString = payloadString.Replace("Host", "主机");
                        payloadString = payloadString.Replace("User-Agent", "用户代理(浏览器)");
                        payloadString = payloadString.Replace("Origin", "源");
                        payloadString = payloadString.Replace("Referer", "引用");
                        this.BeginInvoke(interfaceUpdateHandleCapture_o, payloadString.Trim()+ "\r\n");
                        label7.Text = "HTTP请求";
                        Thread.Sleep(200);
                    }
                    if (tcpPacket.Syn) {
                        strCaptureData1 += "正在建立连接（syn）\r\n";
                        label4.Text = "正在建立连接（syn）";
                        Thread.Sleep(200);
                    }
                    if (tcpPacket.Ack)
                    {
                        strCaptureData1 += "已与服务器建立连接（ack）\r\n";
                        label6.Text = "已与服务器建立连接（ack）";
                        Thread.Sleep(200);
                    }
                    if (tcpPacket.Ack && tcpPacket.Psh)
                    {
                        strCaptureData1 += "正在向服务器传输数据（ack-psh）\r\n";
                    }
                    if (tcpPacket.Fin) {
                        strCaptureData1 += "请求关闭通道（Fin）\r\n";
                    }
                    this.BeginInvoke(interfaceUpdateHandleCapture, strCaptureData1);
                }
                if ((tcpPacket.SourcePort.ToString() == "80" || tcpPacket.SourcePort.ToString() == "443") && ipv4Packet.SourceAddress.ToString() == ipordomaintxt.Text)
                {
                    if (payloadString.Trim() != "")
                    {
                        payloadString = payloadString.Replace("HTTP", "状态码：HTTP");
                        payloadString = payloadString.Replace("Server", "软件版本");
                        payloadString = payloadString.Replace("X-Powered-By", "技术框架");
                        payloadString = payloadString.Replace("Date", "发送的时间");
                        this.BeginInvoke(interfaceUpdateHandleCapture_o_response, payloadString.Trim()+ "\r\n");
                        label9.Text = "HTTP响应";
                        Thread.Sleep(200);
                    }
                    
                    if (tcpPacket.Ack && tcpPacket.Syn)
                    {
                        strCaptureData2 += "服务器已经应答（syn-ack）\r\n";
                        label5.Text = "服务器已经应答（syn-ack）";
                        Thread.Sleep(200);
                    }
                    if (tcpPacket.Ack && tcpPacket.Psh)
                    {
                        strCaptureData2 += "服务器正在传输数据（ack-psh）\r\n";
                        
                    }
                    this.BeginInvoke(interfaceUpdateHandleCapture, strCaptureData2);
                }
            }
        }
        private  void UpdateTextCaptureBox(string strText)
        {
            if (strText != "")
            {
                textCaptureBox.Text = strText + "\r\n"+ textCaptureBox.Text;
            }
        }
        private void UpdateTextCaptureBox_o(string strText)
        {
            if (strText != "")
            {
                textCaptureBoxDecode.Text = strText + "\r\n"+ textCaptureBoxDecode.Text;
            }
        }
        private void UpdateTextCaptureBox_o_response(string strText) {
            if (strText != "")
            {
                textCaptureBoxDecode1.Text = strText + "\r\n"+ textCaptureBoxDecode1.Text;
            }
        }
        private void cleartcppacketbt_Click(object sender, EventArgs e)
        {
            label4.Text = "";
            label5.Text = "";
            label6.Text = "";
            
            textCaptureBox.Text = "";
           
        }
        private void clearhttppacketbt_Click(object sender, EventArgs e)
        {
            textCaptureBoxDecode.Text = "";
            textCaptureBoxDecode1.Text = "";
            label7.Text = "";
            label9.Text = "";
        }

      
    }
}
