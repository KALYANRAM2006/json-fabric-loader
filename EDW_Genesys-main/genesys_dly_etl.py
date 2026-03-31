from datetime import datetime, timedelta
import requests
import json
import os
import pandas as pd
import numpy as np
import oracledb as cx
import sys, os
import re
import json
import pandas as pd
import numpy as np
import time
from dateutil.relativedelta import relativedelta
import smtplib  
from email import encoders
from email.message import Message
from email.mime.audio import MIMEAudio
from email.mime.base import MIMEBase
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from dotenv import load_dotenv
load_dotenv()

#returns Create Oracle table statement and bulk insert Oracle Statement with input as table name and dataframe
def create_insert_stmt(tname,df):
    tabname=tname
    y=df.dtypes
    y=y.reset_index()
    cols=pd.DataFrame(y)
    cols.columns=('name','type')
    cols['name']=cols['name'].str.replace('^[_ ]+', '', regex=True)
    cols['name']=cols['name'].str.replace('[/\.]', '_', regex=True)
    cols['name']=cols['name'].str.replace('[-.]', '_', regex=True)
    cols['name']=cols['name'].str[-30:]
    cols['OracleType']='VARCHAR2(4000)'
    createstmt=''
    createstmt='create table '+ tabname+ ' ('
    for index, row in cols.iterrows():
        if row['name'] in ['GROUP','Group','group']:
            row['name'] = row['name']+'_'
        createstmt=createstmt+str(row['name'])+'  '+row['OracleType']+' ,'
    createstmt=createstmt[:-1]+' )'
    insert_stmt = 'insert into '+ tabname+ ' ('
    for index, row in cols.iterrows():
        insert_stmt=insert_stmt+row['name']+','
    insert_stmt=insert_stmt[:-1]+' ) VALUES ('
    for index, row in cols.iterrows():
        insert_stmt=insert_stmt+':'+row['name']+','
    insert_stmt=insert_stmt[:-1]+')'   
    return(createstmt,insert_stmt)
#Chunks lists
def chunk_list(lst,chunk_size):
    for i in range (0,len(lst),chunk_size):
        yield lst[i:i + chunk_size]

def dataset(Connection,Query):
    cursor=Connection.cursor()
    try:
        cursor.execute(Query)
        #names is set to first column of cursor.description array
        names = [x[0] for x in cursor.description ]
        rows = cursor.fetchall()
        #create Dataframe with rows resultset object and name the columns with the names object
        return pd.DataFrame(rows,columns=names)
    finally:
        if cursor is not None:
            cursor.close()
def col_type_map(ctype):
    if ctype == 'object':
        return 'VARCHAR2(4000)'
    elif ctype =='float64':
        return 'number(15,3)'
    elif ctype =='int64':
        return 'INTEGER'
    else:
        return 'VARCHAR2(4000)'    
def exec_Oracle_stmt(con,stmt,many,listofvals):
    cur = con.cursor()
    if not many :
        #print(stmt)
        cur.execute(stmt)
        con.commit()
#         cur.close()
    else :
        #print(stmt)
        cur.executemany(stmt,listofvals)
        con.commit()

def flatten_dict(d, parent_key='', sep='.'):
    items = {}
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.update(flatten_dict(v, new_key, sep=sep))
        elif isinstance(v, list):
            for i, item in enumerate(v):
                if isinstance(item, dict):
                    items.update(flatten_dict(item, f"{new_key}{sep}{i}", sep=sep))
                else:
                    items[f"{new_key}{sep}{i}"] = item
        else:
            items[new_key] = v
    return items

def ensure_columns(df, columns):
    for col in columns:
        if col not in df.columns:
            df[col] = None
    return df[columns]
# Email function to replace connectionFactory
def sendEmail2(from_email, to_email, subject, body, attach=[], images=[], cc = ''): 
    '''
    Function to send email with attachments and images
    
    from_email: email address of the sender
    to_email: email address of the receiver
    subject: email subject
    body: email body - HTML enabled
    attach: (optional) attachment file paths as a list or string
    images: (optional) image file paths as a list or string
    '''
    
    server = 'csaltr.csmc.edu'
    msg = MIMEMultipart()
    msg['From'] = from_email
    msg['To'] = to_email
    msg['Subject'] = subject
    if cc != '':
        msg['Cc'] = cc
    
    mimetext_content = body
    
    print("Email specifics")
    print("From:", from_email)
    print("To:", to_email)
    print("Cc:", cc)
    print("Subject:", subject)
    print("Body:", body)
    print("")
    
    # attachments
    if isinstance(attach, str):
        attach = [attach]
    
    if isinstance(attach, list) and len(attach) > 0:  
        print("\nFound list of attachments")
        for att_path in attach:          
            print("Attaching a file", att_path)
            att_data = open(att_path, 'rb').read()
            attachment = MIMEApplication(att_data, name=os.path.basename(att_path))
            attachment.add_header('Content-Disposition', 'attachment; filename='+att_path)
            msg.attach(attachment)
    else:
        print("No attachments found")
    
    # images
    if isinstance(images, str):
        images = [images]
    
    if isinstance(images, list) and len(images) > 0:  
        print("\nFound list of images")
        for img_path in images:
            mimetext_content = mimetext_content + "<br><img src='cid:%s'><br>" % (img_path)
            
            print("Attaching image file", img_path)
            img_data = open(img_path, 'rb').read()
            image = MIMEImage(img_data, name=os.path.basename(img_path))
            image.add_header('Content-ID', '<{}>'.format(img_path))
            msg.attach(image)
    else:
        print("No images found")
        
    text = MIMEText(mimetext_content, "html")
    msg.attach(text)
    
    s = smtplib.SMTP(server)
    s.send_message(msg)
    s.quit()

pdsn = cx.makedsn('<<server>>',<<port>>,'<<Oracle DB Servicename>>') 
pdbuname = os.getenv('DB_CLIENT_UNAME')
pdbpwd = os.getenv('DB_CLIENT_PWD')      
conp = cx.connect(pdbuname+'/'+pdbpwd+'@'+pdsn)
curp = conp.cursor()

# Get Genesys Auth token
basekey= os.getenv('GENESYS_API')
url = 'https://login.usw2.pure.cloud/oauth/token'
headers = {
    'Content-Type': 'application/x-www-form-urlencoded',
    'Authorization': f'Basic {basekey}'
}
data = {
    'grant_type': 'client_credentials'
}

response = requests.post(url, headers=headers, data=data)

if response.status_code == 200:
    AUTH_TOKEN = response.json().get('access_token')
    print(f'Auth Token: successful')
else:
    print(f'Failed to get auth token: {response.status_code}')
    print(response.text)
    
# # Use the current date and time
# current_date = datetime.now()

# # Calculate the previous 2 days
# previous_10_days = [(current_date - timedelta(days=i)) for i in range(-1, 2)] # temporary change will  have to rewrite this 

# # Format the dates as strings in the desired format
# formatted_dates = [day.strftime('%Y-%m-%dT07:00:00.000Z') for day in previous_10_days]

# # Construct the desired string format for each of the previous 10 days
# result_strings = [f"{formatted_dates[i]}/{formatted_dates[i-1]}" for i in range(1, len(formatted_dates))]
# ####
#current_date = datetime(2025, 6, 24)  # For demonstration; use datetime.now() in real code
current_date = datetime.now()
# Calculate yesterday and today
yesterday = current_date - timedelta(days=1)
today = current_date

# Format the dates
yesterday_str = yesterday.strftime('%Y-%m-%dT07:00:00.000Z')
today_str = today.strftime('%Y-%m-%dT07:00:00.000Z')

result_strings=['']
# Construct the result string
result_strings[0] = f"{yesterday_str}/{today_str}"

def normalize_conversations_data(response_json):
    # Extract Conversations
    # if not response_json.get('conversations'):
    #     return conversations_df, participants_df, sessions_df, segments_df, metrics_df
    conversations_df = pd.json_normalize(response_json['conversations'])
    # Extract Participants
    participants = []
    for convo in response_json['conversations']:
        for participant in convo.get('participants', []):
            participant_copy = participant.copy()
            participant_copy['conversationId'] = convo['conversationId']
            participants.append(participant_copy)
    participants_df = pd.json_normalize(participants)
    # Extract Sessions
    sessions = []
    for participant in participants:
        for session in participant.get('sessions', []):
            session_copy = session.copy()
            session_copy['participantId'] = participant['participantId']
            session_copy['conversationId'] = participant['conversationId']
            session_copy['activeSkillIds'] = session.get('activeSkillIds') or None # added skill id 06/23/2025
            sessions.append(session_copy)
    sessions_df = pd.json_normalize(sessions)
    # Extract Segments
    segments = []
    for session in sessions:
        for segment in session.get('segments', []):
            segment_copy = segment.copy()
            segment_copy['sessionId'] = session['sessionId']
            segment_copy['participantId'] = session['participantId']
            segment_copy['conversationId'] = session['conversationId']
            segments.append(segment_copy)
    segments_df = pd.json_normalize(segments)
    metrics = []
    for participant in participants:
        for session in participant.get('sessions', []):
            for metric in session.get('metrics', []):
                metric_record = metric.copy()
                metric_record['conversationId'] = participant['conversationId']
                metric_record['participantId'] = participant['participantId']
                metric_record['sessionId'] = session['sessionId']
                metrics.append(metric_record)
    metrics_df = pd.DataFrame(metrics)
    return conversations_df, participants_df, sessions_df, segments_df,metrics_df


######
start = time.time()
# Pulling all the queues

url = "https://api.usw2.pure.cloud/api/v2/routing/queues?pageSize=200"
headers = {
    'Authorization': f'Bearer {AUTH_TOKEN}',
    'Content-Type': 'application/json',
}

response = requests.get(url, headers=headers)
if response.status_code == 200:
    #print( response.json())
    queuelist= response.json()['entities']
    flattened_queuelist = [flatten_dict(d) for d in queuelist]
    qdf = pd.DataFrame(flattened_queuelist)
else:
    raise Exception(f"Failed to fetch assistants: {response.status_code} - {response.text}")

qdf=qdf[['id','name','division.name']]
qdf.columns=['id','name','division_name']
createstmt,insertstmt = create_insert_stmt('GENESYS_QUEUE_DLY',qdf)
# exec_Oracle_stmt(conp,createstmt,'','')
try:
    exec_Oracle_stmt(conp,createstmt,False,'')
except Exception as e:
    print(e)
    print('Table already exists')
truncqueuesql='TRUNCATE TABLE GENESYS_QUEUE_DLY'    
exec_Oracle_stmt(conp,truncqueuesql,False,'')
qdf_N=qdf.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})    
listofvals = qdf.astype(str).values.tolist()
exec_Oracle_stmt(conp,insertstmt,True,listofvals)

dailytableist=['GENESYS_CONVERSATIONS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_v2_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY','GENESYS_WRAPUP_CODES','GENESYS_WRAPUP_CODES_DIVISION','GENESYS_SKILLS_DAILY','GENESYS_USER_PRESENCE_DLY','GENESYS_USER_ROUTING_DLY']
for table in dailytableist:
    truncsql=f'TRUNCATE TABLE {table}'
    print(truncsql)
    exec_Oracle_stmt(conp,truncsql,False,'')
# Data load for skills
def get_all_skills(access_token):
    url = "https://api.usw2.pure.cloud/api/v2/routing/skills?pageSize=200"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to fetch assistants: {response.status_code} - {response.text}")
try:
    skills = get_all_skills(AUTH_TOKEN)
    print(' SKILLS ')
    # print(queues)
    skillslist=skills['entities']
    # queues_userlist = [flatten_dict(d) for d in queues]
    skills_df = pd.DataFrame(skillslist)
except Exception as e:
    print(e)
skills_N_df=skills_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
listofvals = skills_N_df.astype(str).values.tolist()
# exec_Oracle_stmt(conp,insertstmt,True,listofvals)
createstmt,insertstmt = create_insert_stmt('GENESYS_SKILLS_DAILY',skills_N_df)

try:
    exec_Oracle_stmt(conp,createstmt,'','')
except Exception as e:
    print(f'Error in create statement and probably table already exists {e}')
exec_Oracle_stmt(conp,insertstmt,True,listofvals)
instmt = '''insert into GENESYS_SKILLS select * from GENESYS_SKILLS_DAILY a where not exists (select 1 from GENESYS_SKILLS b where a.id=b.id)'''
try:
    exec_Oracle_stmt(conp,instmt,'','')
except Exception as e:
    print(f'There is an error inserting to the genesys_users and has an error {e}')


def get_all_users(access_token):
    url = "https://api.usw2.pure.cloud/api/v2/users?pageSize=500"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
 
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to fetch assistants: {response.status_code} - {response.text}")
def normalize_users_data(response_json):
    users = response_json.get('entities', [])
 
    users_flat = []
    divisions_flat = []
    locations_flat = []
    roles_flat = []
    user_roles_flat = []
 
    for user in users:
        user_id = user.get('id')
 
        # Flatten user info
        users_flat.append({
            'userId': user_id,
            'name': user.get('name'),
            'email': user.get('email'),
            'username': user.get('username'),
            'department': user.get('department'),
            'divisionId': user.get('division', {}).get('id'),
            'locationId': user.get('location', {}).get('id')
        })
 
        # Extract division
        division = user.get('division')
        if division:
            divisions_flat.append({
                'divisionId': division.get('id'),
                'divisionName': division.get('name')
            })
 
        # Extract location
        location = user.get('location')
        if location:
            locations_flat.append({
                'locationId': location.get('id'),
                'locationName': location.get('name')
            })
 
        # Extract roles (many-to-many)
        for role in user.get('roles', []):
            roles_flat.append({
                'roleId': role.get('id'),
                'roleName': role.get('name')
            })
            user_roles_flat.append({
                'userId': user_id,
                'roleId': role.get('id')
            })
 
    # Create DataFrames
    users_df = pd.DataFrame(users_flat)
    divisions_df = pd.DataFrame(divisions_flat).drop_duplicates()
    locations_df = pd.DataFrame(locations_flat).drop_duplicates()
    roles_df = pd.DataFrame(roles_flat).drop_duplicates()
    user_roles_df = pd.DataFrame(user_roles_flat)
 
    # # Clean column names
    # for df in [users_df, divisions_df, locations_df, roles_df, user_roles_df]:
    #     df.columns = df.columns.str.replace('.', '_', regex=False)
 
    return users_df, divisions_df, locations_df, roles_df, user_roles_df
try:
    users = get_all_users(AUTH_TOKEN)
    users_df, divisions_df, locations_df, roles_df, user_roles_df = normalize_users_data(users)
    users_N_df=users_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
    listofvals = users_N_df.astype(str).values.tolist()
    # exec_Oracle_stmt(conp,insertstmt,True,listofvals)
    try:
        createstmt,insertstmt = create_insert_stmt('GENESYS_USERS_DLY',users_N_df)
        exec_Oracle_stmt(conp,createstmt,'','')
    except Exception as e:
        print(e)
        print('Table already exists') 
    #exec_Oracle_stmt(conp,createstmt,'','')
    exec_Oracle_stmt(conp,insertstmt,True,listofvals)
    instmt = '''insert into genesys_users select * from GENESYS_USERS_DLY a where not exists (select 1 from genesys_users b where a.userid=b.userid)'''
    try:
        exec_Oracle_stmt(conp,instmt,'','')
    except Exception as e:
        print(f'There is an error inserting to the genesys_users and has an error {e}')
except Exception as e:
    print(e)
    print('Table already exists')    

def get_all_wrapupcodes(access_token):
    url = "https://api.usw2.pure.cloud/api/v2/routing/wrapupcodes?pageSize=250"
    headers = {
        'Authorization': f'Bearer {access_token}',
        'Content-Type': 'application/json'
    }
 
    response = requests.get(url, headers=headers)
    if response.status_code == 200:
        return response.json()
    else:
        raise Exception(f"Failed to fetch wrapupcodes: {response.status_code} - {response.text}")

def normalize_wrapupcodes_data(response_json):
    wrapupcodes = response_json.get('entities', [])
 
    wrapupcodes_flat = []
    divisions_flat = []

 
    for wrapupcode in wrapupcodes:
        wrapupcodes_id = wrapupcode.get('id')
 
        # Flatten user info
        wrapupcodes_flat.append({
            'wrapupcodeId': wrapupcodes_id,
            'name': wrapupcode.get('name'),
            'divisionId': wrapupcode.get('division', {}).get('id'),
            'description': wrapupcode.get('description'),
            'dateCreated': wrapupcode.get('dateCreated'),
            'dateModified': wrapupcode.get('dateModified'),
            'createdBy': wrapupcode.get('createdBy'),
            'modifiedBy': wrapupcode.get('modifiedBy'),
            'selfUri': wrapupcode.get('selfUri')
        })

        # Extract division
        division = wrapupcode.get('division')
        if division:
            divisions_flat.append({
                'wrapupcodeId':wrapupcodes_id,
                'divisionId': division.get('id'),
                'divisionName': division.get('name')
            })
 

 
    # Create DataFrames
    wrapupcodes_df = pd.DataFrame(wrapupcodes_flat)
    wrapupcode_division_df = pd.DataFrame(divisions_flat).drop_duplicates()
 
    # # Clean column names
    # for df in [users_df, divisions_df, locations_df, roles_df, user_roles_df]:
    #     df.columns = df.columns.str.replace('.', '_', regex=False)
 
    return wrapupcodes_df, wrapupcode_division_df
        
try:
    wrapupcodes = get_all_wrapupcodes(AUTH_TOKEN)
    print(' WRAPUPCODES ')
    wrapupcodes_df, wrapupcode_division_df=normalize_wrapupcodes_data(wrapupcodes)




    
except Exception as e:
    print(e)
wrapupcodes_N_df=wrapupcodes_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
listofvals = wrapupcodes_N_df.astype(str).values.tolist()
# exec_Oracle_stmt(conp,insertstmt,True,listofvals)
createstmt,insertstmt = create_insert_stmt('GENESYS_WRAPUP_CODES',wrapupcodes_N_df)
# exec_Oracle_stmt(conp,createstmt,'','')
try:
    exec_Oracle_stmt(conp,createstmt,False,'')
except Exception as e:
    print(e)
    print('Table already exists')
exec_Oracle_stmt(conp,insertstmt,True,listofvals)

wrapupcode_division_N_df=wrapupcode_division_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
listofvals = wrapupcode_division_N_df.astype(str).values.tolist()
# exec_Oracle_stmt(conp,insertstmt,True,listofvals)
createstmt,insertstmt = create_insert_stmt('GENESYS_WRAPUP_CODES_DIVISION',wrapupcode_division_N_df)
# exec_Oracle_stmt(conp,createstmt,'','')
try:
    exec_Oracle_stmt(conp,createstmt,False,'')
except Exception as e:
    print(e)
    print('Table already exists')
exec_Oracle_stmt(conp,insertstmt,True,listofvals)    

for item in qdf['id']:
    print(item)
    queue_id = item
    # Set headers
    headers = {
        "Authorization": f"Bearer {AUTH_TOKEN}",
        "Content-Type": "application/json"
    }
    # Define the request payload (adjust the interval as needed)
    payload = {
        "interval": f"{result_strings[0]}",
        "order": "asc",
        "orderBy": "conversationStart",
        "paging": {
            "pageSize": 100,
            "pageNumber": 1
        },
        "segmentFilters": [
            {
                "type": "and",
                "predicates": [
                    {
                        "type": "dimension",
                        "dimension": "queueId",
                        "operator": "matches",
                        "value": f"{queue_id}"
                    }
                ]
            }
        ]
    }
     # Create the conversation details job
    base_url = "https://api.usw2.pure.cloud"
    job_request_url = f"{base_url}/api/v2/conversations/details/jobs"
    print(job_request_url)
    response = requests.post('https://api.usw2.pure.cloud/api/v2/analytics/conversations/details/jobs', headers=headers, json=payload)
    if response.ok:
        job_data = response.json()
        job_id = job_data.get("jobId")
        print(f"Job created with ID: {job_id}")
    else:
        print("Error creating job:", response.text)
        exit(1)
     # Poll the job status until it is complete
    job_status_url = f"https://api.usw2.pure.cloud/api/v2/analytics/conversations/details/jobs/{job_id}"
    while True:
        status_response = requests.get(job_status_url, headers=headers)
        if status_response.ok:
            status_data = status_response.json()
            state = status_data.get("state")
            print("Job state:", state)
            if state == "FULFILLED":
                conversation_results = status_data.get("results")
                print("Job complete! Conversation details:")
                url = job_status_url
                headers = {
                    'Authorization': f'Bearer {AUTH_TOKEN}',
                    'Content-Type': 'application/json',
                }
                jobresulturl=f"https://api.usw2.pure.cloud/api/v2/analytics/conversations/details/jobs/{job_id}/results"
                all_conversations = []
                next_url = f"https://api.usw2.pure.cloud/api/v2/analytics/conversations/details/jobs/{job_id}/results"
                
                while next_url:
                    response = requests.get(next_url, headers=headers)
                    if not response.ok:
                        print("Error retrieving results:", response.text)
                        break
                
                    data = response.json()
                    all_conversations.extend(data.get("conversations", []))
                
                    cursor = data.get("cursor")
                    if cursor:
                        next_url = f"https://api.usw2.pure.cloud/api/v2/analytics/conversations/details/jobs/{job_id}/results?cursor={cursor}"
                    else:
                        next_url = None
                
                if all_conversations:
                    combined_data = {"conversations": all_conversations}
                    conversations_df, participants_df, sessions_df, segments_df, metrics_df = normalize_conversations_data(combined_data)
                
                # response = requests.get(jobresulturl, headers=headers)
                # if (response.json().get('conversations')):
                #     conversations_df, participants_df, sessions_df, segments_df,metrics_df = normalize_conversations_data(response.json())
                    conversations_df = ensure_columns(conversations_df,['conversationEnd', 'conversationId', 'conversationStart', 'divisionIds',
           'mediaStatsMinConversationMos', 'mediaStatsMinConversationRFactor','originatingDirection'])
                    conversations_N_participants_df=conversations_df[['conversationEnd', 'conversationId', 'conversationStart', 'divisionIds',
           'mediaStatsMinConversationMos', 'mediaStatsMinConversationRFactor','originatingDirection']]
                    conversations_N_participants_df=conversations_N_participants_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
                    conversations_N_participants_df['queueid']=queue_id
                    listofvals = conversations_N_participants_df.astype(str).values.tolist()
                    createstmt,insertstmt = create_insert_stmt('GENESYS_CONVERSATIONS_DLY',conversations_N_participants_df)
                    try:
                        exec_Oracle_stmt(conp,createstmt,False,'')
                    except Exception as e:
                        print(e)
                        print('Table already exists')
                    exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    # Participants load start
                    participants_df=ensure_columns(participants_df,['externalContactId', 'participantId', 'participantName', 'purpose', 'conversationId','userId'])
                    participants_N_sessions_df=participants_df[['externalContactId', 'participantId', 'participantName', 'purpose', 'conversationId','userId']]
                    participants_N_sessions_df.columns = participants_N_sessions_df.columns.str.replace('.','_',regex=False)
                    participants_N_sessions_df.columns = participants_N_sessions_df.columns.str.replace(' ','_',regex=False)
                    participants_N_sessions_df=participants_N_sessions_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
                    listofvals = participants_N_sessions_df.astype(str).values.tolist()
                    # exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    createstmt,insertstmt = create_insert_stmt('GENESYS_CONVERSATIONS_PARTICIPANTS_DLY',participants_N_sessions_df)
                    try:
                        exec_Oracle_stmt(conp,createstmt,False,'')
                    except Exception as e:
                        print(e)
                        print('Table already exists')
                    exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    #participants load end
                    #session load start
                    sessions_df = ensure_columns(sessions_df,['ani', 'direction', 'dnis', 'edgeId', 'mediaType', 'protocolCallId',
                           'provider', 'recording', 'remoteNameDisplayable', 'requestedRoutings',
                            'sessionDnis', 'sessionId', 
                           'mediaEndpointStats', 'metrics', 'participantId',
                           'conversationId', 'peerId','activeSkillIds'])
                    sessions_N_segments_df=sessions_df[['ani', 'direction', 'dnis', 'edgeId', 'mediaType', 'protocolCallId',
                           'provider', 'recording', 'remoteNameDisplayable', 'requestedRoutings',
                            'sessionDnis', 'sessionId', 
                           'mediaEndpointStats', 'metrics', 'participantId',
                           'conversationId', 'peerId','activeSkillIds']]
                    sessions_N_segments_df.columns = sessions_N_segments_df.columns.str.replace('.','_',regex=False)
                    sessions_N_segments_df.columns = sessions_N_segments_df.columns.str.replace(' ','_',regex=False)
                    sessions_N_segments_df=sessions_N_segments_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
                    listofvals = sessions_N_segments_df.astype(str).values.tolist()
                    # exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    createstmt,insertstmt = create_insert_stmt('GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY',sessions_N_segments_df)
                    try:
                        exec_Oracle_stmt(conp,createstmt,False,'')
                    except Exception as e:
                        print(e)
                        print('Table already exists')
                    exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    #session load end
                    #session v2 load start (with queue_id)
                    sessions_v2_df = sessions_df[['ani', 'direction', 'dnis', 'edgeId', 'mediaType', 'protocolCallId',
                           'provider', 'recording', 'remoteNameDisplayable', 'requestedRoutings',
                            'sessionDnis', 'sessionId',
                           'mediaEndpointStats', 'metrics', 'participantId',
                           'conversationId', 'peerId','activeSkillIds']].copy()
                    sessions_v2_df.columns = sessions_v2_df.columns.str.replace('.','_',regex=False)
                    sessions_v2_df.columns = sessions_v2_df.columns.str.replace(' ','_',regex=False)
                    sessions_v2_df['queue_id'] = queue_id
                    sessions_v2_df=sessions_v2_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
                    listofvals_v2 = sessions_v2_df.astype(str).values.tolist()
                    createstmt_v2,insertstmt_v2 = create_insert_stmt('GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_v2_DLY',sessions_v2_df)
                    try:
                        exec_Oracle_stmt(conp,createstmt_v2,False,'')
                    except Exception as e:
                        print(e)
                        print('Table already exists')
                    exec_Oracle_stmt(conp,insertstmt_v2,True,listofvals_v2)
                    #session v2 load end
                    #metrics load start
                    metrics_N_df=metrics_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
                    listofvals = metrics_N_df.astype(str).values.tolist()
                    # exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    createstmt,insertstmt = create_insert_stmt('GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY',metrics_N_df)
                    try:
                        exec_Oracle_stmt(conp,createstmt,False,'')
                    except Exception as e:
                        print(e)
                        print('Table already exists')
                    exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    #metrics load end
                    # #segment load start
                    segments_df = ensure_columns(segments_df, ['conference', 'segmentEnd', 'segmentStart', 'segmentType', 'sessionId','participantId', 'conversationId', 'disconnectType', 'queueId', 'wrapUpCode','errorCode'])

                    segments_df=segments_df[['conference', 'segmentEnd', 'segmentStart', 'segmentType', 'sessionId','participantId', 'conversationId', 'disconnectType', 'queueId', 'wrapUpCode','errorCode']]
                    segments_N_df=segments_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
                    listofvals = segments_N_df.astype(str).values.tolist()
                    # exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    createstmt,insertstmt = create_insert_stmt('GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY',segments_N_df)
                    try:
                        exec_Oracle_stmt(conp,createstmt,False,'')
                    except Exception as e:
                        print(e)
                        print('Table already exists')
                    exec_Oracle_stmt(conp,insertstmt,True,listofvals)
                    # Segments load end
                

                break
            else:
                # Wait before polling again
                time.sleep(5)
        else:
            print("Error checking job status:", status_response.text)
            break
# dailytableist=['GENESYS_CONVERSATIONS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY']
# for table in dailytableist:
#     insertsql = f'INSERT INTO {table.replace("_DLY","_HISTORY")} SELECT DISTINCT * FROM {table}' #20250721 added distinct to avoid duplicates
#     print(insertsql)
#     exec_Oracle_stmt(conp,insertsql,False,'')            

#User details (agent)
def start_async_job(interval):
    payload = {
        "interval": interval,
        "paging": {
            "pageSize": 200,
            "pageNumber": 1
        }
    }
    response = requests.post(f"https://api.usw2.pure.cloud/api/v2/analytics/users/details/jobs", headers=headers, json=payload)
    response.raise_for_status()
    return response.json()['jobId']

def wait_for_job_fulfillment(job_id):
    url = f"https://api.usw2.pure.cloud/api/v2/analytics/users/details/jobs/{job_id}"
    while True:
        response = requests.get(url, headers=headers)
        response.raise_for_status()
        state = response.json()['state']
        if state == 'FULFILLED':
            break
        elif state in ['FAILED', 'CANCELLED', 'EXPIRED']:
            raise Exception(f"Job {job_id} failed with state: {state}")
        time.sleep(5)

def fetch_all_results(job_id):
    results_url = f"https://api.usw2.pure.cloud/api/v2/analytics/users/details/jobs/{job_id}/results"
    user_data = []

    while True:
        response = requests.get(results_url, headers=headers)
        response.raise_for_status()
        data = response.json()
        user_data.extend(data.get("userDetails", []))
        cursor = data.get("cursor")
        if not cursor:
            break
        results_url = f"https://api.usw2.pure.cloud/api/v2/analytics/users/details/jobs/{job_id}/results?cursor={cursor}"

    return user_data

def normalize_user_details_to_dataframes(user_data):
    presence_records = []
    routing_records = []

    for user in user_data:
        user_id = user.get('userId')

        for presence in user.get('primaryPresence', []):
            presence_records.append({
                "userId": user_id,
                "startTime": presence.get('startTime'),
                "endTime": presence.get('endTime'),
                "systemPresence": presence.get('systemPresence'),
                "organizationPresenceId": presence.get('organizationPresenceId')
            })

        for routing in user.get('routingStatus', []):
            routing_records.append({
                "userId": user_id,
                "startTime": routing.get('startTime'),
                "endTime": routing.get('endTime'),
                "routingStatus": routing.get('routingStatus')
            })

    # Ensure DataFrames have all expected columns even if records are missing
    presence_columns = ["userId", "startTime", "endTime", "systemPresence", "organizationPresenceId"]
    routing_columns = ["userId", "startTime", "endTime", "routingStatus"]

    presence_df = pd.DataFrame(presence_records, columns=presence_columns)
    routing_df = pd.DataFrame(routing_records, columns=routing_columns)

    return presence_df, routing_df
interval=result_strings[0]
job_id = start_async_job(interval)
print(f"Started job: {job_id}")

wait_for_job_fulfillment(job_id)
print(f"Job {job_id} is fulfilled")

data = fetch_all_results(job_id)
presence_df, routing_df = normalize_user_details_to_dataframes(data)

#user (agent) presence and routing inserts into daily
presence_N_df=presence_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
listofvals = presence_N_df.astype(str).values.tolist()
# exec_Oracle_stmt(conp,insertstmt,True,listofvals)
createstmt,insertstmt = create_insert_stmt('GENESYS_USER_PRESENCE_DLY',presence_N_df)
try:
    exec_Oracle_stmt(conp,createstmt,False,'')
except Exception as e:
    print(e)
    print('Table already exists')
exec_Oracle_stmt(conp,insertstmt,True,listofvals)
routing_N_df=routing_df.replace({pd.NA: '', pd.NaT: '', float('nan'): ''})
listofvals = routing_N_df.astype(str).values.tolist()
# exec_Oracle_stmt(conp,insertstmt,True,listofvals)
createstmt,insertstmt = create_insert_stmt('GENESYS_USER_ROUTING_DLY',routing_N_df)
try:
    exec_Oracle_stmt(conp,createstmt,False,'')
except Exception as e:
    print(e)
    print('Table already exists')
exec_Oracle_stmt(conp,insertstmt,True,listofvals)

dailytableist=['GENESYS_CONVERSATIONS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_v2_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_SEGMENTS_DLY','GENESYS_USER_PRESENCE_DLY','GENESYS_USER_ROUTING_DLY']
for table in dailytableist:
    insertsql = f'INSERT INTO {table.replace("_DLY","_HISTORY")} SELECT DISTINCT * FROM {table}' #20250721 added distinct to avoid duplicates
    print(insertsql)
    exec_Oracle_stmt(conp,insertsql,False,'')   
# end = time.time()
# print(f"Elapsed time: {end - start:.4f} seconds") 
# addition to insert into transformed table.
#20250825 adding updates and transform tables
dailytransformtableist=['GENESYS_CONVERSATIONS_DLY_VW','GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_METRICS_DLY_VW','GENESYS_USER_PRESENCE_DLY_VW']
for table in dailytransformtableist:
    insertsql = f'INSERT INTO {table.replace("_DLY_VW","_HISTORY_VW_TBL")} SELECT DISTINCT * FROM {table}' 
    print(insertsql)
    exec_Oracle_stmt(conp,insertsql,False,'')   
end = time.time()
print(f"Elapsed time: {end - start:.4f} seconds") 

updatesql='''update  APPL_CLIENT.GENESYS_CONVERSATIONS_PARTICIPANTS_SESS_HISTORY set ACTIVESKILLIDS =REGEXP_REPLACE(ACTIVESKILLIDS, '\[.*?\]', '') where  activeskillids is not null '''
exec_Oracle_stmt(conp,updatesql,False,'') 
conp.commit()
#20250825 end modifictions
df = dataset(conp,"select * from genesys_etl_dly_run_stats")
html_table = df.to_html(index=False, border=1, classes='dataframe table table-striped')
bodytext=f"""
        Hi ,
    Genesys Data has been successfully pulled from the Genesys API and loaded into the APPL_CLIENT schema in EDWP.

    <br><br> {html_table}
    <br><br>
    Date Range : {result_strings[0]}<br><br>
    Time taken for the ETL job to run: {end - start:.4f} seconds<br><br>


        Thanks,<br>
        EDW Theia App team @groupeisdwprod@cshs.org
        <br>"""
sendEmail2(from_email = 'groupeisdwprod@cshs.org',
                                            to_email = 'Kazu.Shimasaki@cshs.org,Lily.Chen2@cshs.org',
                                            cc = 'groupeisdwprod@cshs.org',
                                            subject = 'Genesys Data Pull from API is complete for the day',
                                            body = bodytext)