import math
import mediapipe as mp

mp_pose = mp.solutions.pose

class PoseClassifier:
    """
    A comprehensive yoga pose classifier using MediaPipe pose detection.
    Supports both common and advanced yoga poses with real-time feedback.
    """
    
    # Pose difficulty levels
    BEGINNER_POSES = [
        'Mountain Pose',
        'Child Pose',
        'Cat Pose',
        'Cow Pose',
        'Downward Dog',
        'Plank Pose'
    ]
    
    INTERMEDIATE_POSES = [
        'Warrior I Pose',
        'Warrior II Pose',
        'Tree Pose',
        'Triangle Pose',
        'Cobra Pose'
    ]
    
    ADVANCED_POSES = [
        'Headstand',
        'Handstand',
        'Scorpion Pose',
        'Wheel Pose',
        'Locust Pose',
        'Peacock Pose'
    ]
    
    # Pose descriptions and benefits
    POSE_DESCRIPTIONS = {
        'Mountain Pose': {
            'description': 'Foundation pose for building strength and awareness',
            'benefits': 'Improves posture, strengthens legs and core',
            'duration': '30-60 seconds',
            'difficulty': 'Beginner'
        },
        'Child Pose': {
            'description': 'Calming restorative pose',
            'benefits': 'Reduces stress, stretches hips and back',
            'duration': '1-5 minutes',
            'difficulty': 'Beginner'
        },
        'Cat Pose': {
            'description': 'Warm-up pose that stretches the spine',
            'benefits': 'Increases spinal flexibility, massages organs',
            'duration': '30 seconds each',
            'difficulty': 'Beginner'
        },
        'Cow Pose': {
            'description': 'Warm-up pose that opens the chest',
            'benefits': 'Improves spine flexibility, stimulates organs',
            'duration': '30 seconds each',
            'difficulty': 'Beginner'
        },
        'Downward Dog': {
            'description': 'Fundamental inversion and transition pose',
            'benefits': 'Stretches hamstrings, calves, shoulders; builds strength',
            'duration': '1-3 minutes',
            'difficulty': 'Beginner'
        },
        'Plank Pose': {
            'description': 'Foundational strength-building pose',
            'benefits': 'Strengthens core, shoulders, and arms',
            'duration': '30-60 seconds',
            'difficulty': 'Beginner'
        },
        'Warrior I Pose': {
            'description': 'Standing power pose for strength and focus',
            'benefits': 'Builds strength in legs, opens hips and chest',
            'duration': '30-60 seconds each side',
            'difficulty': 'Intermediate'
        },
        'Warrior II Pose': {
            'description': 'Standing balance and strength pose',
            'benefits': 'Strengthens legs, builds endurance, improves focus',
            'duration': '30-60 seconds each side',
            'difficulty': 'Intermediate'
        },
        'Tree Pose': {
            'description': 'Balance and focus pose',
            'benefits': 'Improves balance, strengthens legs, calms the mind',
            'duration': '30-60 seconds each side',
            'difficulty': 'Intermediate'
        },
        'Triangle Pose': {
            'description': 'Full-body stretch and standing pose',
            'benefits': 'Stretches hamstrings and sides, builds leg strength',
            'duration': '30-60 seconds each side',
            'difficulty': 'Intermediate'
        },
        'Cobra Pose': {
            'description': 'Backbend that opens the chest',
            'benefits': 'Strengthens spine, opens chest, improves posture',
            'duration': '15-30 seconds',
            'difficulty': 'Intermediate'
        },
        'Headstand': {
            'description': 'Advanced inversion for strength and circulation',
            'benefits': 'Increases blood flow to brain, builds neck and shoulder strength',
            'duration': '10-60 seconds',
            'difficulty': 'Advanced'
        },
        'Handstand': {
            'description': 'Advanced inversion requiring significant strength',
            'benefits': 'Builds shoulder and arm strength, improves balance',
            'duration': '10-30 seconds',
            'difficulty': 'Advanced'
        },
        'Scorpion Pose': {
            'description': 'Advanced backbend with arm balance',
            'benefits': 'Strengthens arms and shoulders, opens chest deeply',
            'duration': '10-30 seconds',
            'difficulty': 'Advanced'
        },
        'Wheel Pose': {
            'description': 'Deep backbend for flexibility',
            'benefits': 'Opens chest and hips, strengthens back and arms',
            'duration': '15-30 seconds',
            'difficulty': 'Advanced'
        },
        'Locust Pose': {
            'description': 'Prone backbend for back strength',
            'benefits': 'Strengthens entire back body, improve posture',
            'duration': '15-30 seconds',
            'difficulty': 'Advanced'
        },
        'Peacock Pose': {
            'description': 'Advanced arm balance requiring core and arm strength',
            'benefits': 'Builds strength in arms, wrists, and core',
            'duration': '10-20 seconds',
            'difficulty': 'Advanced'
        }
    }
    
    @staticmethod
    def calculate_angle(landmark1, landmark2, landmark3):
        """
        Calculate the angle between three landmarks.
        
        Args:
            landmark1, landmark2, landmark3: Tuples of (x, y, z) coordinates
            
        Returns:
            angle: The calculated angle in degrees (0-360)
        """
        x1, y1, _ = landmark1
        x2, y2, _ = landmark2
        x3, y3, _ = landmark3
        
        angle = math.degrees(math.atan2(y3 - y2, x3 - x2) - math.atan2(y1 - y2, x1 - x2))
        
        if angle < 0:
            angle += 360
        
        return angle
    
    @staticmethod
    def calculate_distance(landmark1, landmark2):
        """
        Calculate Euclidean distance between two landmarks.
        
        Args:
            landmark1, landmark2: Tuples of (x, y, z) coordinates
            
        Returns:
            distance: The Euclidean distance
        """
        x1, y1, z1 = landmark1
        x2, y2, z2 = landmark2
        
        distance = math.sqrt((x2 - x1) ** 2 + (y2 - y1) ** 2 + (z2 - z1) ** 2)
        return distance
    
    @staticmethod
    def is_pose_valid(landmarks):
        """Check if landmarks are valid and sufficient for pose detection"""
        return landmarks and len(landmarks) >= 33
    
    # ==================== BEGINNER POSES ====================
    
    @staticmethod
    def check_mountain_pose(landmarks):
        """
        Mountain Pose (Tadasana) - Standing with feet together, arms by sides
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            
            # Check if body is relatively straight and feet are together
            left_leg_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_leg_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            # Check foot proximity
            foot_distance = PoseClassifier.calculate_distance(left_ankle, right_ankle)
            
            if (left_leg_angle > 160 and left_leg_angle < 200 and
                right_leg_angle > 160 and right_leg_angle < 200 and
                foot_distance < 0.15):
                score = 0.9
                feedback = "Great Mountain Pose! Keep your feet together and weight evenly distributed."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Mountain Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_child_pose(landmarks):
        """
        Child Pose (Balasana) - Kneeling with torso bent forward
        """
        try:
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            nose = landmarks[mp_pose.PoseLandmark.NOSE.value]
            
            # Check if hips are bent and torso is folded
            if (left_hip[1] > left_knee[1] and right_hip[1] > right_knee[1] and
                nose[1] > left_shoulder[1] and nose[1] > right_shoulder[1]):
                score = 0.85
                feedback = "Good Child Pose! Relax your shoulders and breathe deeply."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Child Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_cat_pose(landmarks):
        """
        Cat Pose (Marjaryasana) - On hands and knees with arched spine
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            
            # Check if in tabletop position with spine arched
            left_arm_angle = PoseClassifier.calculate_angle(left_shoulder, left_elbow, landmarks[7])
            right_arm_angle = PoseClassifier.calculate_angle(right_shoulder, right_elbow, landmarks[8])
            
            # Check spine curvature (hips higher than shoulders indicates arch)
            if (left_arm_angle > 80 and left_arm_angle < 120 and
                right_arm_angle > 80 and right_arm_angle < 120):
                score = 0.8
                feedback = "Good Cat Pose! Press your palms down and arch your spine more."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Cat Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_cow_pose(landmarks):
        """
        Cow Pose (Bitilasana) - On hands and knees with arched back and chest lifted
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            nose = landmarks[mp_pose.PoseLandmark.NOSE.value]
            
            # Check if shoulders are lower than hips (back arch) and looking up
            if (left_shoulder[1] > left_hip[1] and right_shoulder[1] > right_hip[1] and
                nose[1] < left_shoulder[1]):
                score = 0.85
                feedback = "Good Cow Pose! Continue to lift your chest and look gently upward."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Cow Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_downward_dog(landmarks):
        """
        Downward Dog (Adho Mukha Svanasana) - Inverted V shape
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            
            # Check if hips are higher than shoulders and legs are straight
            left_leg_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_leg_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            if (left_hip[1] < left_shoulder[1] and right_hip[1] < right_shoulder[1] and
                left_leg_angle > 150 and right_leg_angle > 150):
                score = 0.9
                feedback = "Excellent Downward Dog! Keep your head neutral and press palms firmly."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Downward Dog: {e}")
            return 0, None
    
    @staticmethod
    def check_plank_pose(landmarks):
        """
        Plank Pose - Straight body alignment from head to heels
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            
            # Check if body is in straight line (shoulders, hips, knees aligned)
            left_body_angle = PoseClassifier.calculate_angle(left_shoulder, left_hip, left_knee)
            right_body_angle = PoseClassifier.calculate_angle(right_shoulder, right_hip, right_knee)
            
            if (left_body_angle > 160 and left_body_angle < 200 and
                right_body_angle > 160 and right_body_angle < 200 and
                left_shoulder[1] < left_hip[1] and right_shoulder[1] < right_hip[1]):
                score = 0.95
                feedback = "Perfect Plank! Engage your core and shoulders."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Plank Pose: {e}")
            return 0, None
    
    # ==================== INTERMEDIATE POSES ====================
    
    @staticmethod
    def check_warrior_i_pose(landmarks):
        """
        Warrior I Pose (Virabhadrasana I) - Front leg bent, back leg straight
        """
        try:
            # Front leg (left assumed)
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            
            # Back leg (right assumed)
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            
            # Arms
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
            
            left_knee_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_knee_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            left_shoulder_angle = PoseClassifier.calculate_angle(left_elbow, left_shoulder, left_hip)
            right_shoulder_angle = PoseClassifier.calculate_angle(right_elbow, right_shoulder, right_hip)
            
            if ((left_knee_angle > 80 and left_knee_angle < 130 and
                 right_knee_angle > 160 and right_knee_angle < 195) or
                (right_knee_angle > 80 and right_knee_angle < 130 and
                 left_knee_angle > 160 and left_knee_angle < 195)):
                score = 0.85
                feedback = "Good Warrior I! Square your hips forward and reach your arms up."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Warrior I Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_warrior_ii_pose(landmarks):
        """
        Warrior II Pose - Side facing with bent front knee
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
            left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
            right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
            
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            
            left_elbow_angle = PoseClassifier.calculate_angle(left_shoulder, left_elbow, left_wrist)
            right_elbow_angle = PoseClassifier.calculate_angle(right_shoulder, right_elbow, right_wrist)
            
            left_shoulder_angle = PoseClassifier.calculate_angle(left_elbow, left_shoulder, left_hip)
            right_shoulder_angle = PoseClassifier.calculate_angle(right_hip, right_shoulder, right_elbow)
            
            left_knee_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_knee_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            # Check Warrior II conditions
            if (left_elbow_angle > 165 and left_elbow_angle < 195 and
                right_elbow_angle > 165 and right_elbow_angle < 195 and
                left_shoulder_angle > 80 and left_shoulder_angle < 110 and
                right_shoulder_angle > 80 and right_shoulder_angle < 110):
                if ((left_knee_angle > 80 and left_knee_angle < 130) or
                    (right_knee_angle > 80 and right_knee_angle < 130)):
                    score = 0.9
                    feedback = "Excellent Warrior II! Ground your feet and open your hips."
                    return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Warrior II Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_tree_pose(landmarks):
        """
        Tree Pose - Balance on one leg with other foot on inner thigh
        """
        try:
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            
            left_knee_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_knee_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            # Check if one leg is straight and other is bent
            if ((left_knee_angle > 165 and left_knee_angle < 195 and
                 (right_knee_angle > 80 and right_knee_angle < 120 or
                  right_knee_angle > 315 and right_knee_angle < 360)) or
                (right_knee_angle > 165 and right_knee_angle < 195 and
                 (left_knee_angle > 80 and left_knee_angle < 120 or
                  left_knee_angle > 315 and left_knee_angle < 360))):
                score = 0.85
                feedback = "Good Tree Pose! Focus on your balance and keep your hips level."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Tree Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_triangle_pose(landmarks):
        """
        Triangle Pose (Trikonasana) - Extended side angle pose
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            
            left_leg_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_leg_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            # Check if legs are extended
            if ((left_leg_angle > 160 and left_leg_angle < 195) or
                (right_leg_angle > 160 and right_leg_angle < 195)):
                # Check if torso is extended to the side
                if abs(left_shoulder[0] - left_hip[0]) > 0.1 or abs(right_shoulder[0] - right_hip[0]) > 0.1:
                    score = 0.8
                    feedback = "Good Triangle Pose! Keep your legs straight and extend through your fingertips."
                    return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Triangle Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_cobra_pose(landmarks):
        """
        Cobra Pose (Bhujangasana) - Prone backbend with straight arms
        """
        try:
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_ankle = landmarks[mp_pose.PoseLandmark.LEFT_ANKLE.value]
            right_ankle = landmarks[mp_pose.PoseLandmark.RIGHT_ANKLE.value]
            
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
            
            left_hip_knee_angle = PoseClassifier.calculate_angle(left_hip, left_knee, left_ankle)
            right_hip_knee_angle = PoseClassifier.calculate_angle(right_hip, right_knee, right_ankle)
            
            left_hip_shoulder_angle = PoseClassifier.calculate_angle(left_hip, left_shoulder, left_elbow)
            right_hip_shoulder_angle = PoseClassifier.calculate_angle(right_hip, right_shoulder, right_elbow)
            
            # Check for Cobra conditions
            if (left_hip_knee_angle > 160 and left_hip_knee_angle < 200 and
                right_hip_knee_angle > 160 and right_hip_knee_angle < 200):
                if ((left_hip_shoulder_angle > 0 and left_hip_shoulder_angle < 40) or
                    (right_hip_shoulder_angle > 320 and right_hip_shoulder_angle < 360)):
                    score = 0.85
                    feedback = "Great Cobra Pose! Press your chest forward and relax your shoulders down."
                    return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Cobra Pose: {e}")
            return 0, None
    
    # ==================== ADVANCED POSES ====================
    
    @staticmethod
    def check_headstand(landmarks):
        """
        Headstand (Sirsasana) - Inversion with head and arms supporting
        """
        try:
            head = landmarks[mp_pose.PoseLandmark.NOSE.value]
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            
            # Check if head is below shoulders and hips are above shoulders
            if (head[1] > left_shoulder[1] and head[1] > right_shoulder[1] and
                (left_hip[1] < left_shoulder[1] or right_hip[1] < right_shoulder[1])):
                score = 0.8
                feedback = "Good Headstand prep! Keep your weight distributed evenly."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Headstand: {e}")
            return 0, None
    
    @staticmethod
    def check_handstand(landmarks):
        """
        Handstand (Adho Mukha Vrksasana) - Inversion with hands supporting
        """
        try:
            left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
            right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            
            # Check if wrists are below shoulders and hips are above shoulders
            if (left_wrist[1] > left_shoulder[1] and right_wrist[1] > right_shoulder[1] and
                (left_hip[1] < left_shoulder[1] or right_hip[1] < right_shoulder[1])):
                score = 0.75
                feedback = "Good Handstand form! Keep your shoulders engaged."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Handstand: {e}")
            return 0, None
    
    @staticmethod
    def check_wheel_pose(landmarks):
        """
        Wheel Pose (Urdhva Mukha Svanasana) - Deep backbend
        """
        try:
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            
            # Check if back is deeply arched
            if (left_shoulder[1] > left_hip[1] and right_shoulder[1] > right_hip[1]):
                score = 0.8
                feedback = "Good Wheel Pose! Press your feet down and lift your chest higher."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Wheel Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_locust_pose(landmarks):
        """
        Locust Pose (Salabhasana) - Prone backbend with legs and arms lifted
        """
        try:
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            left_knee = landmarks[mp_pose.PoseLandmark.LEFT_KNEE.value]
            right_knee = landmarks[mp_pose.PoseLandmark.RIGHT_KNEE.value]
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            
            # Check if hips are lifted and shoulders are up
            if (left_hip[1] < left_knee[1] and right_hip[1] < right_knee[1]):
                score = 0.8
                feedback = "Good Locust Pose! Engage your glutes and keep your neck neutral."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Locust Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_scorpion_pose(landmarks):
        """
        Scorpion Pose (Vrschikasana) - Advanced arm balance with backbend
        """
        try:
            left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
            right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            
            # Check if in arm balance with hips elevated
            if ((left_wrist[1] < left_elbow[1] < left_hip[1]) and
                (right_wrist[1] < right_elbow[1] < right_hip[1])):
                score = 0.7
                feedback = "Good Scorpion Pose form! Focus on balance and stability."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Scorpion Pose: {e}")
            return 0, None
    
    @staticmethod
    def check_peacock_pose(landmarks):
        """
        Peacock Pose (Pincha Mayurasana) - Forearm balance
        """
        try:
            left_wrist = landmarks[mp_pose.PoseLandmark.LEFT_WRIST.value]
            right_wrist = landmarks[mp_pose.PoseLandmark.RIGHT_WRIST.value]
            left_elbow = landmarks[mp_pose.PoseLandmark.LEFT_ELBOW.value]
            right_elbow = landmarks[mp_pose.PoseLandmark.RIGHT_ELBOW.value]
            left_shoulder = landmarks[mp_pose.PoseLandmark.LEFT_SHOULDER.value]
            right_shoulder = landmarks[mp_pose.PoseLandmark.RIGHT_SHOULDER.value]
            left_hip = landmarks[mp_pose.PoseLandmark.LEFT_HIP.value]
            right_hip = landmarks[mp_pose.PoseLandmark.RIGHT_HIP.value]
            
            # Check if in forearm balance with hips elevated
            if ((left_wrist[1] > left_elbow[1] > left_shoulder[1]) and
                (right_wrist[1] > right_elbow[1] > right_shoulder[1]) and
                (left_hip[1] < left_shoulder[1] or right_hip[1] < right_shoulder[1])):
                score = 0.75
                feedback = "Good Peacock Pose! Maintain strong core engagement."
                return score, feedback
            
            return 0, None
        except Exception as e:
            print(f"Error checking Peacock Pose: {e}")
            return 0, None
    
    @classmethod
    def classify_pose(cls, landmarks):
        """
        Classify the detected pose and return the pose name, confidence score, and feedback.
        
        Args:
            landmarks: List of detected landmarks from MediaPipe
            
        Returns:
            Tuple of (pose_name, confidence_score, feedback)
        """
        if not cls.is_pose_valid(landmarks):
            return 'Unknown Pose', 0, 'No valid landmarks detected'
        
        # Check all poses and find the best match
        pose_checks = [
            # Beginner poses
            cls.check_mountain_pose,
            cls.check_child_pose,
            cls.check_cat_pose,
            cls.check_cow_pose,
            cls.check_downward_dog,
            cls.check_plank_pose,
            # Intermediate poses
            cls.check_warrior_i_pose,
            cls.check_warrior_ii_pose,
            cls.check_tree_pose,
            cls.check_triangle_pose,
            cls.check_cobra_pose,
            # Advanced poses
            cls.check_headstand,
            cls.check_handstand,
            cls.check_wheel_pose,
            cls.check_locust_pose,
            cls.check_scorpion_pose,
            cls.check_peacock_pose,
        ]
        
        best_score = 0
        best_pose = 'Unknown Pose'
        best_feedback = 'Try adjusting your pose alignment'
        
        for check_func in pose_checks:
            score, feedback = check_func(landmarks)
            if score > best_score:
                best_score = score
                best_pose = check_func.__doc__.split('\n')[1].strip()
                best_feedback = feedback if feedback else best_feedback
        
        return best_pose, best_score, best_feedback
    
    @classmethod
    def get_pose_info(cls, pose_name):
        """
        Get detailed information about a pose.
        
        Args:
            pose_name: The name of the pose
            
        Returns:
            Dictionary with pose details or None if not found
        """
        return cls.POSE_DESCRIPTIONS.get(pose_name)
    
    @classmethod
    def get_all_poses(cls):
        """Get all available poses grouped by difficulty"""
        return {
            'beginner': cls.BEGINNER_POSES,
            'intermediate': cls.INTERMEDIATE_POSES,
            'advanced': cls.ADVANCED_POSES
        }
    
    @classmethod
    def get_pose_progression(cls, current_pose):
        """
        Get suggested next poses based on current pose difficulty.
        
        Args:
            current_pose: The current pose name
            
        Returns:
            List of suggested next poses
        """
        if current_pose in cls.BEGINNER_POSES:
            return cls.INTERMEDIATE_POSES[:2]
        elif current_pose in cls.INTERMEDIATE_POSES:
            return cls.ADVANCED_POSES[:2]
        else:
            return cls.ADVANCED_POSES
