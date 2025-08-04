from flask import Flask, render_template, request, jsonify, session, redirect, url_for
import json
import os
from datetime import datetime
import random

app = Flask(__name__)
app.secret_key = 'turtle_soup_secret_key'

# 游戏数据存储
GAMES_FILE = 'games.json'
PLAYERS_FILE = 'players.json'

def load_games():
    """加载游戏数据"""
    if os.path.exists(GAMES_FILE):
        with open(GAMES_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_games(games):
    """保存游戏数据"""
    with open(GAMES_FILE, 'w', encoding='utf-8') as f:
        json.dump(games, f, ensure_ascii=False, indent=2)

def load_players():
    """加载玩家数据"""
    if os.path.exists(PLAYERS_FILE):
        with open(PLAYERS_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_players(players):
    """保存玩家数据"""
    with open(PLAYERS_FILE, 'w', encoding='utf-8') as f:
        json.dump(players, f, ensure_ascii=False, indent=2)

# 预设的海龟汤故事
DEFAULT_STORIES = [
    {
        "title": "神秘的电话",
        "story": "一个人在房间里接了一个电话，然后自杀了。",
        "answer": "这个人是一个灯塔管理员，电话是来自救援队的。灯塔的灯熄灭了，救援队打电话来确认灯塔是否有人。管理员意识到自己忘记开灯，导致船只可能遇难，因此自杀。",
        "difficulty": 3,
        "hints": ["这个人的工作与安全有关", "电话的内容很重要", "这个人的行为与责任感有关"]
    },
    {
        "title": "奇怪的房间",
        "story": "一个人走进一个房间，关上门，然后死了。",
        "answer": "这个人走进的是冰箱。他是一名清洁工，在清洁冰箱时不小心被关在里面，最终因缺氧而死。",
        "difficulty": 2,
        "hints": ["房间不是普通的房间", "这个人的工作是什么？", "关门的后果是什么？"]
    },
    {
        "title": "餐厅的悲剧",
        "story": "一个人在餐厅点了一份鱼，吃了一口就自杀了。",
        "answer": "这个人以前在海上遇难，在救生艇上漂流时，为了生存不得不吃同伴的尸体。现在他点的鱼让他想起了那段痛苦的经历。",
        "difficulty": 4,
        "hints": ["这个人有过特殊的经历", "鱼让他想起了什么？", "自杀的原因与过去有关"]
    }
]

@app.route('/')
def index():
    """首页"""
    return render_template('index.html')

@app.route('/tutorial')
def tutorial():
    """新手教程"""
    return render_template('tutorial.html')

@app.route('/create')
def create_game():
    """创建游戏页面"""
    return render_template('create.html')

@app.route('/play')
def play_game():
    """游戏页面"""
    return render_template('play.html')

@app.route('/api/stories')
def get_stories():
    """获取所有故事"""
    games = load_games()
    all_stories = DEFAULT_STORIES + games
    return jsonify(all_stories)

@app.route('/api/create', methods=['POST'])
def create_story():
    """创建新故事"""
    data = request.json
    games = load_games()
    
    new_story = {
        "id": len(games) + 1,
        "title": data['title'],
        "story": data['story'],
        "answer": data['answer'],
        "difficulty": int(data['difficulty']),
        "hints": data['hints'].split('\n') if data['hints'] else [],
        "created_at": datetime.now().isoformat()
    }
    
    games.append(new_story)
    save_games(games)
    
    return jsonify({"success": True, "message": "故事创建成功！"})

@app.route('/api/start_game', methods=['POST'])
def start_game():
    """开始游戏"""
    data = request.json
    story_id = data.get('story_id')
    game_mode = data.get('mode', 'single')  # single 或 multi
    
    # 获取故事
    all_stories = DEFAULT_STORIES + load_games()
    story = None
    
    if story_id:
        # 查找指定故事
        for s in all_stories:
            if s.get('id') == story_id:
                story = s
                break
    else:
        # 随机选择故事
        story = random.choice(all_stories)
    
    if not story:
        return jsonify({"success": False, "message": "未找到故事"})
    
    # 创建游戏会话
    game_session = {
        "story_id": story.get('id'),
        "title": story['title'],
        "story": story['story'],
        "answer": story['answer'],
        "difficulty": story['difficulty'],
        "hints": story['hints'],
        "mode": game_mode,
        "questions": [],
        "hints_used": 0,
        "start_time": datetime.now().isoformat(),
        "status": "playing"
    }
    
    session['current_game'] = game_session
    return jsonify({
        "success": True,
        "game": game_session
    })

@app.route('/api/ask_question', methods=['POST'])
def ask_question():
    """提问"""
    data = request.json
    question = data['question']
    
    if 'current_game' not in session:
        return jsonify({"success": False, "message": "没有进行中的游戏"})
    
    game = session['current_game']
    answer = game['answer'].lower()
    question_lower = question.lower()
    
    # 简单的关键词匹配逻辑
    response = "否"
    if any(keyword in answer for keyword in question_lower.split()):
        response = "是"
    elif "为什么" in question or "原因" in question or "怎么" in question:
        response = "需要更多信息"
    elif "谁" in question:
        response = "需要更多信息"
    elif "什么时候" in question or "时间" in question:
        response = "需要更多信息"
    elif "哪里" in question or "地点" in question:
        response = "需要更多信息"
    
    # 记录问题
    game['questions'].append({
        "question": question,
        "response": response,
        "timestamp": datetime.now().isoformat()
    })
    
    session['current_game'] = game
    return jsonify({
        "success": True,
        "response": response,
        "questions": game['questions']
    })

@app.route('/api/use_hint')
def use_hint():
    """使用提示"""
    if 'current_game' not in session:
        return jsonify({"success": False, "message": "没有进行中的游戏"})
    
    game = session['current_game']
    if game['hints_used'] >= len(game['hints']):
        return jsonify({"success": False, "message": "没有更多提示了"})
    
    hint = game['hints'][game['hints_used']]
    game['hints_used'] += 1
    
    session['current_game'] = game
    return jsonify({
        "success": True,
        "hint": hint,
        "hints_used": game['hints_used'],
        "total_hints": len(game['hints'])
    })

@app.route('/api/submit_answer', methods=['POST'])
def submit_answer():
    """提交答案"""
    data = request.json
    player_answer = data['answer']
    
    if 'current_game' not in session:
        return jsonify({"success": False, "message": "没有进行中的游戏"})
    
    game = session['current_game']
    correct_answer = game['answer'].lower()
    player_answer_lower = player_answer.lower()
    
    # 简单的相似度检查
    similarity = 0
    correct_words = correct_answer.split()
    player_words = player_answer_lower.split()
    
    for word in player_words:
        if word in correct_words:
            similarity += 1
    
    similarity_score = similarity / len(correct_words) if correct_words else 0
    
    # 计算表现评分
    questions_count = len(game['questions'])
    hints_used = game['hints_used']
    
    # 评分算法：基础分5星，根据问题数量和提示使用情况调整
    base_score = 5
    question_penalty = min(questions_count * 0.2, 2)  # 最多扣2分
    hint_penalty = hints_used * 0.5  # 每个提示扣0.5分
    similarity_bonus = similarity_score * 1  # 相似度奖励
    
    final_score = max(1, min(5, base_score - question_penalty - hint_penalty + similarity_bonus))
    final_score = round(final_score)
    
    # 判断是否基本正确
    is_correct = similarity_score > 0.3  # 30%相似度算基本正确
    
    game['status'] = 'completed'
    game['end_time'] = datetime.now().isoformat()
    game['player_answer'] = player_answer
    game['is_correct'] = is_correct
    game['score'] = final_score
    
    session['current_game'] = game
    
    return jsonify({
        "success": True,
        "is_correct": is_correct,
        "score": final_score,
        "correct_answer": game['answer'],
        "similarity_score": similarity_score
    })

@app.route('/api/game_history')
def get_game_history():
    """获取游戏历史"""
    players = load_players()
    return jsonify(players)

@app.route('/api/save_result', methods=['POST'])
def save_result():
    """保存游戏结果"""
    if 'current_game' not in session:
        return jsonify({"success": False, "message": "没有游戏结果可保存"})
    
    game = session['current_game']
    players = load_players()
    
    player_name = request.json.get('player_name', '匿名玩家')
    
    result = {
        "player_name": player_name,
        "story_title": game['title'],
        "story_difficulty": game['difficulty'],
        "score": game['score'],
        "questions_count": len(game['questions']),
        "hints_used": game['hints_used'],
        "is_correct": game['is_correct'],
        "play_time": game['start_time'],
        "completed_time": game['end_time']
    }
    
    players.append(result)
    save_players(players)
    
    # 清除当前游戏会话
    session.pop('current_game', None)
    
    return jsonify({"success": True, "message": "结果已保存"})

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000) 