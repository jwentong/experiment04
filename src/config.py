"""教学模型配置：外线为模拟端点，不连接真实电话网。"""
USERS=[str(n) for n in range(1001,1009)]
TRUNKS={'T1':(1,9),'T2':(1,10)}
ROUTES=[{'prefix':'9','length':4,'group':'OUT'}]
DIAL_MS=5000
RING_MS=10000
