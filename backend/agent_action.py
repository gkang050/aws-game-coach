import json
import boto3
import os
from lambda_function import lambda_handler as analyze_video

def lambda_handler(event, context):
    """
    Bedrock Agent Action Handler
    Handles action group invocations from the Bedrock Agent
    """
    print(f"Agent event: {json.dumps(event)}")
    
    # Parse the agent request
    agent = event['agent']
    action_group = event['actionGroup']
    function = event['function']
    parameters = event.get('parameters', [])
    
    # Convert parameters list to dict
    params_dict = {p['name']: p['value'] for p in parameters}
    
    print(f"Action: {action_group}/{function}")
    print(f"Parameters: {params_dict}")
    
    # Route to appropriate function
    if function == 'analyzeGameplay':
        return handle_analyze_gameplay(params_dict, context)
    elif function == 'getPlayerStats':
        return handle_get_player_stats(params_dict)
    elif function == 'suggestTrainingDrills':
        return handle_suggest_drills(params_dict)
    else:
        return {
            'response': {
                'actionGroup': action_group,
                'function': function,
                'functionResponse': {
                    'responseBody': {
                        'TEXT': {
                            'body': json.dumps({'error': f'Unknown function: {function}'})
                        }
                    }
                }
            }
        }

def handle_analyze_gameplay(params, context):
    """Analyze gameplay video"""
    s3_key = params.get('s3Key')
    coach_style = params.get('coachStyle', 'coach')
    # Use Nova Pro by default for video analysis (supports S3 URI)
    ai_model = params.get('aiModel', 'us.amazon.nova-pro-v1:0')
    
    if not s3_key:
        return create_response('analyzeGameplay', {
            'error': 'Missing s3Key parameter'
        })
    
    # Call the existing video analysis Lambda
    analysis_event = {
        'body': json.dumps({
            's3Key': s3_key,
            'coachStyle': coach_style,
            'aiModel': ai_model
        }),
        'httpMethod': 'POST',
        'path': '/analyze'
    }
    
    try:
        result = analyze_video(analysis_event, context)
        response_body = json.loads(result['body'])
        
        # Format for agent
        formatted_response = {
            'analysis': response_body.get('coachingInsights', {}),
            'processingTime': response_body.get('processingTime', 0)
        }
        
        return create_response('analyzeGameplay', formatted_response)
    except Exception as e:
        print(f"Error analyzing gameplay: {str(e)}")
        return create_response('analyzeGameplay', {
            'error': str(e)
        })

def handle_get_player_stats(params):
    """Get player statistics (mock for now)"""
    player_id = params.get('playerId', 'unknown')
    
    # Mock stats - in production, this would query a database
    stats = {
        'playerId': player_id,
        'gamesPlayed': 42,
        'averageScore': 1250,
        'winRate': 0.65,
        'improvementTrend': 'increasing',
        'strengths': ['positioning', 'teamwork'],
        'weaknesses': ['aim accuracy', 'resource management']
    }
    
    return create_response('getPlayerStats', stats)

def handle_suggest_drills(params):
    """Suggest training drills based on weaknesses"""
    weaknesses = params.get('weaknesses', '').split(',')
    skill_level = params.get('skillLevel', 'intermediate')
    
    # Mock drill suggestions - in production, use a knowledge base
    drills = {
        'aim accuracy': [
            'Practice tracking moving targets for 15 minutes daily',
            'Use aim training maps with varying difficulty',
            'Focus on crosshair placement at head level'
        ],
        'positioning': [
            'Study pro player positioning in similar scenarios',
            'Practice holding angles and cover usage',
            'Review your deaths and analyze positioning mistakes'
        ],
        'resource management': [
            'Set economy goals before each round',
            'Practice full-buy vs eco-round decision making',
            'Track your resource usage patterns'
        ]
    }
    
    suggested_drills = []
    for weakness in weaknesses:
        weakness = weakness.strip().lower()
        if weakness in drills:
            suggested_drills.extend(drills[weakness])
    
    if not suggested_drills:
        suggested_drills = ['Focus on fundamentals', 'Review game basics', 'Watch tutorial videos']
    
    return create_response('suggestTrainingDrills', {
        'drills': suggested_drills,
        'skillLevel': skill_level,
        'estimatedTimePerDrill': '15-30 minutes'
    })

def create_response(function_name, response_data):
    """Create properly formatted agent response"""
    return {
        'response': {
            'actionGroup': 'GameCoachActions',
            'function': function_name,
            'functionResponse': {
                'responseBody': {
                    'TEXT': {
                        'body': json.dumps(response_data)
                    }
                }
            }
        }
    }

