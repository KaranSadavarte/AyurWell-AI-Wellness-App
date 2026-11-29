# AyurWell Voice Coaching - Quick Start Guide

## Installation

### 1. Install Dependencies

```bash
cd e:\primary\Desktop\AyurWell
pip install -r requirements.txt
```

Required packages:
- Flask
- OpenCV (cv2)
- MediaPipe
- Requests
- Werkzeug

### 2. Run the Application

```bash
python app.py
```

The app will start on `http://localhost:5000`

### 3. Navigate to Voice Coach

1. Open browser and go to: `http://localhost:5000/posture`
2. Or click on "Posture Coach" from the home page

## Basic Usage

### First Time Setup

1. **Enable Camera Access**
   - Browser will ask for camera permission
   - Click "Allow" to grant access

2. **Enable Voice (Optional)**
   - Check the "Voice coach" checkbox
   - Check "Guided mode (voice instructions)" for step-by-step help

3. **Select a Pose**
   - Start with beginner poses
   - Try "Mountain Pose" first

### Starting a Session

1. **Select Pose from Dropdown**
   - Choose from 18 available poses
   - Poses are grouped by difficulty

2. **Click "Start Camera"**
   - System will initialize MediaPipe
   - You should see real-time video with pose landmarks

3. **Enter the Pose**
   - Move in front of camera
   - Try to match the reference image on the right
   - Hold the pose steady

4. **Follow Voice Guidance**
   - Listen to corrections
   - Adjust your form based on feedback
   - Score will update in real-time (0-100)

5. **Exit the Pose Safely**
   - Release slowly
   - Take a breath
   - Ready for next pose

6. **Click "Stop Camera" to End**
   - Session will be saved
   - Summary will display with voice message

## Voice Commands

If Annyang is enabled, you can use voice commands:

- **"start camera"** - Begin pose detection
- **"stop camera"** - End detection
- **"next pose"** - Get suggestion for next pose
- **"manual mode"** - Switch to guidance without ML
- **"live mode"** - Switch back to ML mode
- **"guided mode"** - Enable voice instructions

## Features Explained

### Posture Score (0-100)

| Score | Meaning |
|-------|---------|
| 86-100 | Excellent form - maintain position |
| 66-85 | Good form - apply suggested adjustments |
| 0-65 | Needs work - follow the cues carefully |

### Live Correction Cues

Up to 4 real-time suggestions displayed showing:
- What to adjust
- How to improve alignment
- Body part focus areas

### Voice Coach

Two modes:

**Standard Mode** (Voice Coach enabled)
- Provides feedback on detected issues
- Throttled to avoid constant talking
- Only speaks when significant changes detected

**Guided Mode** (Guided mode enabled)
- Step-by-step instructions
- Guidance for entering the pose
- Holds maintenance tips
- Exit instructions

### Session Tracking

Your practice is automatically tracked:
- Pose name
- Duration in pose
- Confidence score
- Timestamp
- Notes

Access statistics: `http://localhost:5000/api/poses/stats`

## Testing Checklist

### ✅ Test 1: Basic Functionality

```
1. Load posture page
2. Select "Mountain Pose"
3. Click "Start Camera"
4. Allow camera access
5. Stand in view
6. Verify score appears
7. Listen to voice feedback
8. Click "Stop Camera"
```

Expected: Score updates, voice feedback plays, no errors in console

### ✅ Test 2: Multiple Poses

```
1. Try Warrior II Pose
2. Move into 90-degree stance
3. Wait for recognition
4. Check score reaches 80+
5. Try Tree Pose
6. Hold position
7. Verify confidence increases
```

Expected: Different poses detected correctly

### ✅ Test 3: Voice Features

```
1. Enable "Voice coach"
2. Enable "Guided mode"
3. Select Mountain Pose
4. Start camera
5. Listen for voice instructions
6. Enter pose
7. Wait for feedback
```

Expected: Voice instructions play smoothly

### ✅ Test 4: Session Tracking

```
1. Complete a pose session
2. Check browser developer console
3. Look for session data in network tab
4. Verify /api/poses/track was called
5. Check /api/poses/stats endpoint
```

Expected: Session data posted successfully

## Troubleshooting

### Camera Not Working?

1. **Check console (F12)** for error messages
2. **Verify camera permissions** - Browser > Settings > Permissions > Camera
3. **Try different pose** - Some triggers easier detection
4. **Ensure good lighting** - Light from front, not backlit
5. **Move back** - Full body should be visible
6. **Close other camera apps** - Only one app can access camera

### Voice Not Working?

1. **Check volume** - System and browser unmuted
2. **Check console (F12)** for JavaScript errors
3. **Test speech directly** in browser console:
   ```javascript
   const utterance = new SpeechSynthesisUtterance('Test');
   window.speechSynthesis.speak(utterance);
   ```
4. **Try different browser** - Chrome, Firefox, Safari all support Speech API
5. **Check "Voice coach" checkbox** - Must be enabled

### Pose Not Detected?

1. **Step back further** - Full body needs visibility
2. **Improve lighting** - Ensure good frontal lighting
3. **Clean camera lens** - Remove dust/dirt
4. **Try beginner pose** - Mountain Pose is easiest
5. **Wait longer** - Detection has ~1 second lag
6. **Check posture accuracy** - Angles must match reference closely

### High Latency?

1. **Close other tabs** - Reduces CPU load
2. **Close other apps** - MediaPipe is CPU intensive  
3. **Switch to Manual Mode** - Disables ML, faster
4. **Reduce resolution** - In camera settings
5. **Check CPU usage** - Monitor for bottlenecks

## Performance Expectations

### System Requirements

Minimum:
- Dual-core processor
- 4GB RAM
- Webcam 720p+
- Modern browser (Chrome 60+, Firefox 55+, Safari 12+)

Recommended:
- Quad-core processor
- 8GB+ RAM
- Webcam 1080p+
- Latest browser version

### Performance Metrics

- **Detection Latency**: 100-300ms
- **Voice Synthesis**: 50-200ms per message
- **Frame Rate**: 15-30 FPS recommended
- **Memory Usage**: ~150-300MB

## API Testing

### Test Pose Detection Endpoint

```bash
curl -X GET "http://localhost:5000/api/poses/all"
```

Expected response:
```json
{
  "beginner": ["Mountain Pose", ...],
  "intermediate": [...],
  "advanced": [...]
}
```

### Test Voice Guidance

```bash
curl -X GET "http://localhost:5000/api/poses/guidance?pose_name=Mountain%20Pose"
```

Expected response:
```json
{
  "ok": true,
  "pose_name": "Mountain Pose",
  "info": {...},
  "voice_guidance": "Entering Mountain Pose..."
}
```

### Test Session Stats

Requires login first:

```bash
curl -X GET "http://localhost:5000/api/poses/stats" \
  -H "Cookie: session=your_session_id"
```

## Next Steps

1. **Practice Progression**
   - Master beginner poses first
   - Progress to intermediate
   - Challenge with advanced poses

2. **Track Progress**
   - Review statistics dashboard
   - Note improvement over time
   - Set personal goals

3. **Customize Setup**
   - Adjust voice rate/pitch if needed
   - Enable/disable features as preferred
   - Configure camera position for best view

4. **Explore Features**
   - Try guided mode
   - Test voice commands
   - Experiment with different poses

## Support

### Check Logs

Flask logs appear in terminal:
- Look for ERROR or WARNING levels
- Note timestamps of issues
- Check error messages

### Browser Console

Press F12 to open developer console:
- Check for JavaScript errors (red X)
- Look for network request failures
- Enable verbose logging if needed

### Database Files

Located in: `e:\primary\Desktop\AyurWell\ayurwell.db`

### Key Files to Review

- `app.py` - Main Flask app
- `pose_classifier.py` - Pose detection logic
- `static/js/voice-coaching-enhanced.js` - Voice coach implementation
- `templates/posture.html` - Frontend UI

## Common Commands for Testing

```bash
# Check Python syntax
python -m py_compile app.py

# Run Flask in debug mode
export FLASK_ENV=development
python app.py

# Check database
sqlite3 ayurwell.db ".tables"

# View session data
sqlite3 ayurwell.db "SELECT * FROM pose_practice LIMIT 10;"

# Check dependencies
pip list | grep -E "Flask|opencv|mediapipe"
```

## Tips for Best Results

1. **Lighting**: Face bright light source, avoid shadows
2. **Distance**: Stand 6-10 feet from camera, full body visible
3. **Background**: Plain background works best
4. **Clothing**: Fitted clothing helps pose detection
5. **Timing**: Hold poses 3-5 seconds for accurate detection
6. **Breathing**: Keep steady, natural breathing
7. **Progression**: Don't rush to advanced poses
8. **Consistency**: Regular practice improves results

## Have Fun! 🧘

The AyurWell voice coaching system is designed to make yoga practice accessible, engaging, and rewarding. Enjoy your journey!
