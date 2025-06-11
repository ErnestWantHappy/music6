using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;

namespace SharpPcapZB
{
    internal class strcode
    {
        public static Encoding GetEncodingByName(string encodingName)
        {
            if (string.IsNullOrEmpty(encodingName))
            {
                throw new ArgumentException("Encoding name cannot be null or empty.", nameof(encodingName));
            }

            try
            {
                // 尝试根据编码名称获取Encoding对象
                return Encoding.GetEncoding(encodingName);
            }
            catch (ArgumentException)
            {
                // 如果编码名称无效，则抛出异常
                throw new ArgumentException($"The encoding name '{encodingName}' is not supported.", nameof(encodingName));
            }
        }


        public static string Decodebyte(byte[] byteArray, string encodestring)
        {
            Encoding encoding = GetEncodingByName(encodestring);
            // 使用UTF8编码读取文件内容
            // 使用UTF8编码将字节数组解码为字符串
            // 假设我们有一个使用UTF-8编码的字节数组
            // byte[] byteArray = { 72, 101, 108, 108, 111, 32, 87, 111, 114, 108, 100, 33 }; // "Hello World!" 的UTF-8编码
            string decodedString = encoding.GetString(byteArray);

            return decodedString;
        }
        public static string Decodestr(string b, string encodestring)
        {
            Encoding encoding = GetEncodingByName(encodestring);
            // 使用UTF8编码读取文件内容
            // 使用UTF8编码将字节数组解码为字符串
            //string decodedString = encoding.GetString(b);
            //string filePath = "example.txt"; // 假设这是一个使用UTF-8编码的文本文件
            //byte[] byteArray = encoding.GetBytes(b);
            byte[] byteArray = strX2tobyte(b);
            string decodedString = encoding.GetString(byteArray);

            // 输出转换后的byte数组
            // foreach (byte b in byteArray)
            // {
            //   Console.Write(b + " ");
            //  }


            return decodedString;
        }

        public static byte[] strX2tobyte(string hexString)
        {
            // 16进制字符串
            //string hexString = "48656C6C6F20576F726C64"; // 例如："Hello World"的16进制表示

            // 确保字符串长度是偶数，因为每个16进制字符表示一个字节（半个字节）
            if (hexString.Length % 2 != 0)
            {
                throw new ArgumentException("Invalid hex string length.");
            }

            // 使用Select和Convert.ToByte转换每个16进制对为字节
            byte[] byteArray = Enumerable.Range(0, hexString.Length)
                                           .Where(x => x % 2 == 0)
                                           .Select(x => Convert.ToByte(hexString.Substring(x, 2), 16))
                                           .ToArray();

            // 输出结果或进行其他操作
            //foreach (var b in byteArray)
            // {
            //    Console.Write("{0:X2} ", b);
            //}
            return byteArray;
        }



        /*        private static readonly Dictionary<string, Encoding> Encodings = new Dictionary<string, Encoding>(StringComparer.OrdinalIgnoreCase)
            {
                { "utf-8", Encoding.UTF8 },
                { "utf-16", Encoding.Unicode }, // UTF-16 LE (Little Endian)
                { "utf-16be", Encoding.BigEndianUnicode }, // UTF-16 BE (Big Endian)
                { "utf-32", Encoding.UTF32 },
                { "ascii", Encoding.ASCII },
                // ... 可以继续添加其他编码方式 ...
            };*/

        /* public static string Decode(byte[] bytes, string encodingName)
         {
             if (bytes == null || encodingName == null)
             {
                 throw new ArgumentNullException(bytes == null ? nameof(bytes) : nameof(encodingName));
             }

             if (!Encodings.TryGetValue(encodingName, out Encoding encoding))
             {
                 throw new ArgumentException($"Unsupported encoding: {encodingName}", nameof(encodingName));
             }

             return encoding.GetString(bytes);
         }
         public static void ListAllEncodings()
         {
             var encodings = Encoding.GetEncodings();
             foreach (var encodingInfo in encodings)
             {
                 try
                 {
                     // 尝试通过代码页获取 Encoding 对象
                     Encoding encoding = Encoding.GetEncoding(encodingInfo.CodePage);
                     Console.WriteLine($"Name: {encoding.WebName}, CodePage: {encodingInfo.CodePage}");
                 }
                 catch (ArgumentException)
                 {
                     // 对于那些不能通过代码页获取的编码，这里会捕获异常
                     // 你可以根据需要添加逻辑来处理这些编码，比如通过名字来获取它们
                     Console.WriteLine($"Name: {encodingInfo.Name}, CodePage: {encodingInfo.CodePage} (Cannot get Encoding instance by code page)");
                 }
             }
         }*/
    }
}
