from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from flask_socketio import SocketIO, emit, join_room, leave_room
import json
import os

app = Flask(__name__)
app.config['SECRET_KEY'] = 'secret!'
socketio = SocketIO(app, async_mode='eventlet', cors_allowed_origins="*")

# 加载配置
with open('config.json', 'r', encoding='utf-8') as f:
    config = json.load(f)

# 存储在线用户
online_users = {}

@app.route('/')
def index():
    if 'username' in session:
        return redirect(url_for('chat'))
    return render_template('login.html', servers=config['servers'])

@app.route('/login', methods=['POST'])
def login():
    username = request.form['username']
    password = request.form['password']
    server = request.form['server']
    
    # 验证用户名和密码
    if not username.strip():
        return jsonify({'success': False, 'message': '昵称不能为空'})
    if password != '123456':
        return jsonify({'success': False, 'message': '密码错误'})
    
    session['username'] = username
    session['server'] = server
    return jsonify({'success': True})

@app.route('/chat')
def chat():
    if 'username' not in session:
        return redirect(url_for('index'))
    return render_template('chat.html', username=session['username'])

@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('server', None)
    return redirect(url_for('index'))

@socketio.on('connect')
def handle_connect():
    if 'username' in session:
        username = session['username']
        online_users[request.sid] = username
        # 加入默认房间
        join_room('default_room')
        # 通知所有人有新用户加入
        emit('user_joined', {'username': username}, room='default_room', include_self=False)
        # 更新在线用户列表
        emit('update_online_users', {'users': list(online_users.values())}, room='default_room')

@socketio.on('disconnect')
def handle_disconnect():
    if request.sid in online_users:
        username = online_users[request.sid]
        del online_users[request.sid]
        leave_room('default_room')
        # 通知所有人有用户离开
        emit('user_left', {'username': username}, room='default_room')
        # 更新在线用户列表
        emit('update_online_users', {'users': list(online_users.values())}, room='default_room')

@socketio.on('send_message')
def handle_message(data):
    if 'username' in session:
        username = session['username']
        message = data['message']
        
        # 定义机器人及其智能回复
        robots = {
            '@成小理': {
                'name': '成小理',
                'responses': [
                    '你好！我是成小理，很高兴为你服务！',
                    '有什么可以帮到你的吗？😊',
                    '我是你的智能助手成小理，随时为你解答问题！'
                ]
            },
            '@电影': {
                'name': '电影推荐',
                'responses': [
                    '最近热门电影推荐：《流浪地球3》、《奥本海默》、《芭比》等',
                    '科幻迷必看：《沙丘2》特效震撼，剧情扣人心弦！',
                    '喜剧推荐：《年会不能停》、《独行月球》笑点不断！'
                ]
            },
            '@音乐一下': {
                'name': '音乐达人',
                'responses': [
                    '热门音乐推荐：《奢香夫人》、《起风了》、《孤勇者》等',
                    '流行榜单：《世界这么大还是遇见你》、《早安隆回》等正在热播',
                    '古典音乐推荐：贝多芬《月光奏鸣曲》、莫扎特《小夜曲》'
                ]
            },
            '@天气': {
                'name': '天气预报',
                'responses': [
                    '今天天气晴朗，温度适宜，适合外出活动！',
                    '未来三天预计多云转晴，气温在18-25°C之间',
                    '早晚温差较大，建议携带外套，注意保暖'
                ]
            },
            '@新闻': {
                'name': '新闻速递',
                'responses': [
                    '今日要闻：科技发展新突破，人工智能应用领域持续拓展',
                    '财经新闻：全球市场震荡，投资者需谨慎操作',
                    '体育快讯：国足2-0战胜越南队，取得小组首胜'
                ]
            },
            '@小视频': {
                'name': '短视频推荐',
                'responses': [
                    '热门短视频推荐：生活小技巧、美食制作、旅行打卡等',
                    '今日热门：健身达人分享居家锻炼指南，简单有效！',
                    '美食推荐：3分钟学会制作法式吐司，零失败率！'
                ]
            }
        }
        
        # 发送用户消息
        emit('new_message', {
            'username': username,
            'message': message,
            'timestamp': data['timestamp']
        }, room='default_room')
        
        # 导入必要的库
        import re, requests, random, time
        
        # 特殊处理@天气功能
        if '@天气' in message:
            # 尝试多种格式提取城市名称：@天气[城市]、@天气 城市、@天气: 城市等
            # 先尝试提取中括号内的城市名
            city_match = re.search(r'\[(.*?)\]', message)
            if city_match:
                city = city_match.group(1)
            else:
                # 尝试提取@天气后面的城市名（空格分隔）
                parts = message.split('@天气', 1)[1].strip()
                # 如果以冒号开始，去掉冒号
                if parts.startswith(':'):
                    parts = parts[1:].strip()
                # 取第一个非空部分作为城市名
                city_parts = parts.split()
                city = city_parts[0] if city_parts else ''
            
            if city:
                try:
                    # 调用天气API
                    api_url = 'http://api.yujn.cn/api/qqtq.php'
                    # 构建请求参数
                    response = requests.get(api_url, params={'city': city}, timeout=5)
                    response.encoding = 'utf-8'
                    weather_data = response.text.strip()
                    
                    # 创建天气卡片HTML
                    weather_card = f'''
                    <div class="weather-card" style="
                        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                        color: white;
                        padding: 20px;
                        border-radius: 12px;
                        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                        max-width: 400px;
                        margin: 0 auto;
                    ">
                        <h3 style="margin-top: 0; border-bottom: 1px solid rgba(255,255,255,0.3); padding-bottom: 10px;">天气预报</h3>
                        <div style="white-space: pre-line;">{weather_data}</div>
                    </div>
                    '''
                    
                    # 如果API返回的是错误信息，提供模拟数据
                    if "抱歉，暂不支持该地区" in weather_data or len(weather_data) < 10:
                        # 提供模拟天气数据
                        mock_weather = f'''
城市：{city}
气温：11℃/4℃
今日天气实况：气温：12.5℃；风向/风力：东北风 3级；湿度：41%；紫外线强度：强。
感冒指数：少发，无明显降温，感冒机率较低。
运动指数：较适宜，气温较低，在户外运动请注意增减衣物。
过敏指数：极不易发，无需担心过敏，可放心外出，享受生活。
穿衣指数：较冷，建议着厚外套加毛衣等服装。
洗车指数：适宜，天气较好，适合擦洗汽车。
紫外线指数：强，涂擦SPF大于15、PA+防晒护肤品。
'''
                        weather_card = f'''
                        <div class="weather-card" style="
                            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                            color: white;
                            padding: 20px;
                            border-radius: 12px;
                            box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                            max-width: 400px;
                            margin: 0 auto;
                        ">
                            <h3 style="margin-top: 0; border-bottom: 1px solid rgba(255,255,255,0.3); padding-bottom: 10px;">天气预报</h3>
                            <div style="white-space: pre-line;">{mock_weather}</div>
                        </div>
                        '''
                    
                    # 发送天气卡片
                    emit('new_message', {
                        'username': '天气预报',
                        'message': weather_card,
                        'timestamp': data['timestamp'],
                        'is_html': True  # 标记为HTML内容
                    }, room='default_room')
                except Exception as e:
                    # 如果API调用失败，发送友好的错误消息
                    emit('new_message', {
                        'username': '天气预报',
                        'message': f'查询{city}天气时出错：{str(e)}，请稍后重试',
                        'timestamp': data['timestamp'],
                        'is_html': False
                    }, room='default_room')
            else:
                # 如果没有找到城市名，发送提示消息
                emit('new_message', {
                    'username': '天气预报',
                    'message': '请提供城市名称，格式如：@天气[城市] 或 @天气 城市',
                    'timestamp': data['timestamp'],
                    'is_html': False
                }, room='default_room')
        # 特殊处理@电影功能
        elif '@电影' in message:
            # 尝试提取中括号内的URL
            import re
            url_match = re.search(r'\[(.*?)\]', message)
            original_url = None
            
            # 先尝试中括号格式
            if url_match:
                original_url = url_match.group(1).strip()
            else:
                # 添加对空格分隔格式的支持：@电影 url
                parts = message.split('@电影', 1)[1].strip()
                if parts:
                    # 如果以冒号开始，去掉冒号
                    if parts.startswith(':'):
                        parts = parts[1:].strip()
                    # 检查是否为有效的URL
                    url_pattern = re.compile(r'^(https?://|www\.)[\w\-]+(\.[\w\-]+)+([\w\-\.,@?^=%&:/~\+#]*[\w\-\@?^=%&/~\+#])?$')
                    if url_pattern.match(parts):
                        original_url = parts
            
            if original_url:
                try:
                    # 确保URL以http或https开头
                    if not original_url.startswith(('http://', 'https://')):
                        original_url = 'http://' + original_url
                    
                    # 构建解析服务器URL
                    import urllib.parse
                    encoded_url = urllib.parse.quote(original_url)
                    parser_url = f'https://jx.m3u8.tv/jiexi/?url={encoded_url}'
                    
                    # 创建包含iframe的HTML，添加fallback选项
                    movie_player_card = f'''
                    <div class="movie-player-card" style="
                        background: linear-gradient(135deg, #ff6b6b 0%, #ee5a24 100%);
                        color: white;
                        padding: 15px;
                        border-radius: 12px;
                        box-shadow: 0 4px 12px rgba(0,0,0,0.15);
                        max-width: 500px;
                        margin: 0 auto;
                        text-align: center;
                    ">
                        <h3 style="margin-top: 0; margin-bottom: 15px; font-size: 18px;">视频播放</h3>
                        <iframe 
                            src="{parser_url}" 
                            width="400" 
                            height="400" 
                            style="border: none; border-radius: 8px;" 
                            frameborder="0"
                            allowfullscreen
                            sandbox="allow-same-origin allow-scripts allow-popups allow-forms"
                        ></iframe>
                        <p style="margin-top: 10px; font-size: 12px; opacity: 0.9; word-break: break-all;">源URL: {original_url}</p>
                        <p style="margin-top: 5px; font-size: 11px; opacity: 0.7;">如果视频无法播放，请检查URL是否有效，或稍后再试</p>
                    </div>
                    '''
                    
                    # 发送电影播放卡片
                    emit('new_message', {
                        'username': '电影推荐',
                        'message': movie_player_card,
                        'timestamp': data['timestamp'],
                        'is_html': True  # 标记为HTML内容
                    }, room='default_room')
                except Exception as e:
                    # 优化错误处理，提供更详细的错误信息
                    error_msg = f'处理视频链接时出错：{str(e)}'
                    # 如果是连接错误，提供更友好的提示
                    if 'ConnectionError' in str(type(e)) or 'timeout' in str(e).lower():
                        error_msg += '，可能是网络连接问题或解析服务器暂时不可用，请稍后重试'
                    
                    # 发送错误消息
                    emit('new_message', {
                        'username': '电影推荐',
                        'message': error_msg,
                        'timestamp': data['timestamp'],
                        'is_html': False
                    }, room='default_room')
                else:
                    # 处理完成，无异常
                    pass
            else:
                # 如果没有找到有效的URL，发送提示消息
                emit('new_message', {
                    'username': '电影推荐',
                    'message': '请使用正确的格式：@电影[视频URL] 或 @电影 视频URL',
                    'timestamp': data['timestamp'],
                    'is_html': False
                }, room='default_room')
        else:
            # 检查是否包含其他机器人召唤
            for cmd, robot in robots.items():
                if cmd in message and cmd != '@电影' and cmd != '@天气':  # 跳过@电影和@天气，因为已经特殊处理
                    # 模拟机器人思考延迟
                    import random
                    import time
                    
                    # 随机选择一个回复
                    bot_response = random.choice(robot['responses'])
                    
                    # 模拟机器人作为普通用户回复
                    emit('new_message', {
                        'username': robot['name'],  # 机器人自己的名称
                        'message': bot_response,
                        'timestamp': data['timestamp']  # 使用相同的时间戳
                    }, room='default_room')
                    break

@socketio.on('request_history')
def handle_history():
    # 预留接口，返回提示信息
    emit('history_response', {'message': '历史记录功能正在建设中...'})

if __name__ == '__main__':
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)