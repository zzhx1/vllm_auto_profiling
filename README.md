# 自动采集profiling工具

1. 自动起server：并且能够监控服务启动完成
2. 自动起benchmark：识别服务启动完成，并启动的benchmark脚本
3. 自动采集profiling：读取log文件信息，持续监控running req数量，达到设定的阈值之后，采集profiling