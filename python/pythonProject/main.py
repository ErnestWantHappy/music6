import turtle

# 设置画笔大小和颜色
pen = turtle.Turtle()
pen.speed(0)
pen.color("blue")

# 移动画笔到起始位置
pen.penup()
pen.goto(-100, 0)
pen.pendown()

# 开始绘制六角星形
pen.right(60)
pen.forward(200)
for _ in range(6):
    pen.left(60)
    pen.forward(200)
    pen.right(120)
    pen.forward(200)
# pen.left(60)
# pen.forward(100)
# pen.right(120)
# pen.forward(100)
# pen.left(60)
# pen.forward(100)
# 结束绘图并隐藏画笔
pen.hideturtle()
turtle.done()