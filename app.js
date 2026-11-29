const GEMINI_API_KEY = "";

const STORAGE_KEYS = {
  USERS: "ayurwell_users",
  SESSION: "ayurwell_session",
  ASSESSMENT: "ayurwell_last_assessment"
};

const views = {
  auth: document.getElementById("authView"),
  home: document.getElementById("homeView"),
  posture: document.getElementById("postureView"),
  questionnaire: document.getElementById("questionnaireView"),
  results: document.getElementById("resultsView")
};

const loginForm = document.getElementById("loginForm");
const registerForm = document.getElementById("registerForm");
const questionnaireForm = document.getElementById("questionnaireForm");
const recommendationCards = document.getElementById("recommendationCards");
const resultSummary = document.getElementById("resultSummary");
const geminiOutput = document.getElementById("geminiOutput");

const showLoginBtn = document.getElementById("showLoginBtn");
const showRegisterBtn = document.getElementById("showRegisterBtn");
const logoutBtn = document.getElementById("logoutBtn");
const startAssessmentBtn = document.getElementById("startAssessmentBtn");
const startPostureBtn = document.getElementById("startPostureBtn");
const backHomeBtn = document.getElementById("backHomeBtn");
const retakeBtn = document.getElementById("retakeBtn");
const homeBtn = document.getElementById("homeBtn");
const geminiBtn = document.getElementById("geminiBtn");
const startCameraBtn = document.getElementById("startCameraBtn");
const stopCameraBtn = document.getElementById("stopCameraBtn");
const postureBackBtn = document.getElementById("postureBackBtn");
const targetPoseSelect = document.getElementById("targetPose");
const postureVideo = document.getElementById("postureVideo");
const postureCanvas = document.getElementById("postureCanvas");
const poseStatus = document.getElementById("poseStatus");
const poseScore = document.getElementById("poseScore");
const poseCues = document.getElementById("poseCues");
const postureCtx = postureCanvas.getContext("2d");

const welcomeTitle = document.getElementById("welcomeTitle");

let currentUser = null;
let latestAnalysis = null;
let poseEstimator = null;
let poseCamera = null;
let postureRunning = false;

init();

function init() {
  bindAuthTabs();
  bindEvents();
  restoreSession();
}

function bindAuthTabs() {
  showLoginBtn.addEventListener("click", () => {
    showLoginBtn.classList.add("active");
    showRegisterBtn.classList.remove("active");
    loginForm.classList.add("active");
    registerForm.classList.remove("active");
  });

  showRegisterBtn.addEventListener("click", () => {
    showRegisterBtn.classList.add("active");
    showLoginBtn.classList.remove("active");
    registerForm.classList.add("active");
    loginForm.classList.remove("active");
  });
}

function bindEvents() {
  registerForm.addEventListener("submit", onRegister);
  loginForm.addEventListener("submit", onLogin);
  questionnaireForm.addEventListener("submit", onQuestionnaireSubmit);
  logoutBtn.addEventListener("click", logout);
  startAssessmentBtn.addEventListener("click", () => showView("questionnaire"));
  startPostureBtn.addEventListener("click", () => showView("posture"));
  backHomeBtn.addEventListener("click", () => showView("home"));
  retakeBtn.addEventListener("click", () => showView("questionnaire"));
  homeBtn.addEventListener("click", () => showView("home"));
  geminiBtn.addEventListener("click", onGeminiEnhance);
  startCameraBtn.addEventListener("click", startPostureCamera);
  stopCameraBtn.addEventListener("click", stopPostureCamera);
  postureBackBtn.addEventListener("click", () => showView("home"));
}

function restoreSession() {
  const session = read(STORAGE_KEYS.SESSION, null);
  if (!session || !session.email) {
    showView("auth");
    return;
  }
  const users = read(STORAGE_KEYS.USERS, []);
  const user = users.find((u) => u.email === session.email);
  if (!user) {
    showView("auth");
    return;
  }
  currentUser = user;
  setHomeIdentity();
  showView("home");
}

function onRegister(event) {
  event.preventDefault();
  const newUser = {
    name: value("regName"),
    email: value("regEmail").toLowerCase(),
    password: value("regPassword"),
    age: Number(value("regAge")),
    gender: value("regGender")
  };

  const users = read(STORAGE_KEYS.USERS, []);
  if (users.some((u) => u.email === newUser.email)) {
    alert("Email already registered. Please login.");
    return;
  }

  users.push(newUser);
  write(STORAGE_KEYS.USERS, users);
  write(STORAGE_KEYS.SESSION, { email: newUser.email });
  currentUser = newUser;
  setHomeIdentity();
  registerForm.reset();
  showView("home");
}

function onLogin(event) {
  event.preventDefault();
  const email = value("loginEmail").toLowerCase();
  const password = value("loginPassword");
  const users = read(STORAGE_KEYS.USERS, []);
  const user = users.find((u) => u.email === email && u.password === password);
  if (!user) {
    alert("Invalid email or password.");
    return;
  }
  currentUser = user;
  write(STORAGE_KEYS.SESSION, { email: user.email });
  setHomeIdentity();
  loginForm.reset();
  showView("home");
}

function logout() {
  stopPostureCamera();
  currentUser = null;
  latestAnalysis = null;
  localStorage.removeItem(STORAGE_KEYS.SESSION);
  showView("auth");
}

function onQuestionnaireSubmit(event) {
  event.preventDefault();

  const profile = collectProfile();
  const analysis = analyzeDosha(profile);
  latestAnalysis = { profile, analysis };
  write(STORAGE_KEYS.ASSESSMENT, latestAnalysis);
  renderResults(latestAnalysis);
  showView("results");
}

function collectProfile() {
  const conditions = Array.from(
    document.querySelectorAll('input[name="conditions"]:checked')
  ).map((cb) => cb.value);
  const symptoms = Array.from(
    document.querySelectorAll('input[name="symptoms"]:checked')
  ).map((cb) => cb.value);

  return {
    conditions,
    symptoms,
    sleepTime: value("sleepTime"),
    wakeTime: value("wakeTime"),
    foodHabit: value("foodHabit"),
    skipMeals: Number(value("skipMeals")),
    waterDaily: Number(value("waterDaily")),
    caffeine: Number(value("caffeine")),
    stressLevel: Number(value("stressLevel")),
    activityLevel: value("activityLevel"),
    digestion: value("digestion"),
    bowel: value("bowel"),
    sleepQuality: value("sleepQuality"),
    bodyFrame: value("bodyFrame"),
    temperature: value("temperature"),
    skin: value("skin"),
    mind: value("mind"),
    energy: value("energy"),
    appetite: value("appetite"),
    cravings: value("cravings"),
    mealTiming: value("mealTiming"),
    screenTime: Number(value("screenTime")),
    sunExposure: value("sunExposure"),
    exerciseMinutes: Number(value("exerciseMinutes")),
    substanceUse: value("substanceUse"),
    menstrualPattern: value("menstrualPattern"),
    goal: value("goal")
  };
}

function analyzeDosha(profile) {
  const score = { vata: 0, pitta: 0, kapha: 0 };
  const reasons = { vata: [], pitta: [], kapha: [] };

  const pushReason = (dosha, line, points = 1) => {
    score[dosha] += points;
    reasons[dosha].push(line);
  };

  if (profile.sleepQuality === "light_broken") pushReason("vata", "Light or broken sleep", 2);
  if (profile.sleepQuality === "heavy_excess") pushReason("kapha", "Heavy or excessive sleep", 2);
  if (profile.digestion === "irregular") pushReason("vata", "Irregular digestion pattern", 2);
  if (profile.digestion === "strong_acidic") pushReason("pitta", "Acidic or intense digestion", 2);
  if (profile.digestion === "slow_heavy") pushReason("kapha", "Slow and heavy digestion", 2);
  if (profile.bowel === "constipation") pushReason("vata", "Constipation tendency", 2);
  if (profile.bowel === "loose") pushReason("pitta", "Loose bowel tendency", 1);

  if (profile.bodyFrame === "thin") pushReason("vata", "Thin/light body frame", 2);
  if (profile.bodyFrame === "medium") pushReason("pitta", "Medium athletic frame", 1);
  if (profile.bodyFrame === "broad") pushReason("kapha", "Broad/heavy body frame", 2);

  if (profile.temperature === "cold") pushReason("vata", "Cold sensitivity", 1);
  if (profile.temperature === "hot") pushReason("pitta", "Heat sensitivity", 2);
  if (profile.skin === "dry") pushReason("vata", "Dry skin tendency", 1);
  if (profile.skin === "sensitive_red") pushReason("pitta", "Sensitive/red skin tendency", 1);
  if (profile.skin === "moist_thick") pushReason("kapha", "Moist or thick skin tendency", 1);

  if (profile.mind === "anxious_fast") pushReason("vata", "Anxious and overthinking mind pattern", 2);
  if (profile.mind === "focused_intense") pushReason("pitta", "Intense and driven mental pattern", 2);
  if (profile.mind === "calm_slow") pushReason("kapha", "Slow and steady mental pattern", 1);

  if (profile.energy === "variable") pushReason("vata", "Variable daily energy", 2);
  if (profile.energy === "sharp") pushReason("pitta", "Sharp but burnout-prone energy", 1);
  if (profile.energy === "stable_slow") pushReason("kapha", "Stable but low/sluggish energy", 2);

  if (profile.foodHabit === "processed") {
    pushReason("vata", "Processed food can increase irregularity", 1);
    pushReason("kapha", "Processed food can increase heaviness", 1);
  }
  if (profile.foodHabit === "fresh_home") pushReason("pitta", "Structured fresh food supports balance", 1);
  if (profile.skipMeals >= 5) pushReason("vata", "Frequent meal skipping", 2);
  if (profile.caffeine >= 4) {
    pushReason("vata", "High caffeine may aggravate restlessness", 1);
    pushReason("pitta", "High caffeine may increase internal heat", 1);
  }
  if (profile.stressLevel >= 8) {
    pushReason("vata", "High stress load", 2);
    pushReason("pitta", "Stress irritability tendency", 1);
  }
  if (profile.activityLevel === "low") pushReason("kapha", "Low activity level", 2);
  if (profile.activityLevel === "high") pushReason("vata", "High activity with depletion risk", 1);

  if (profile.waterDaily < 2) pushReason("vata", "Low hydration pattern", 1);
  if (profile.waterDaily > 4.5) pushReason("kapha", "Very high water intake pattern", 1);
  if (profile.appetite === "variable") pushReason("vata", "Variable appetite", 2);
  if (profile.appetite === "strong") pushReason("pitta", "Strong appetite pattern", 2);
  if (profile.appetite === "low_slow") pushReason("kapha", "Low and slow appetite", 2);

  if (profile.cravings === "salty_crunchy") pushReason("vata", "Salty/crunchy cravings", 1);
  if (profile.cravings === "spicy_sour") pushReason("pitta", "Spicy/sour cravings", 1);
  if (profile.cravings === "sweet_cold") pushReason("kapha", "Sweet/cold cravings", 2);

  if (profile.mealTiming === "irregular") pushReason("vata", "Irregular meal timing", 2);
  if (profile.screenTime > 9) {
    pushReason("vata", "Excessive screen exposure", 1);
    pushReason("pitta", "High sensory load from screens", 1);
  }
  if (profile.sunExposure === "low") pushReason("kapha", "Low sunlight exposure", 1);
  if (profile.sunExposure === "high") pushReason("pitta", "High heat/sun exposure", 1);
  if (profile.exerciseMinutes < 20) pushReason("kapha", "Low daily exercise volume", 2);
  if (profile.exerciseMinutes > 75) pushReason("vata", "Very high daily exercise volume", 1);

  if (profile.substanceUse === "frequent") {
    pushReason("pitta", "Frequent smoking/alcohol can increase heat", 1);
    pushReason("vata", "Frequent smoking/alcohol may disturb sleep and nerves", 1);
  }
  if (profile.substanceUse === "occasional") pushReason("pitta", "Occasional smoking/alcohol", 1);
  if (profile.menstrualPattern === "painful_irregular") {
    pushReason("vata", "Painful or irregular menstrual pattern", 1);
    pushReason("kapha", "Possible hormonal pattern", 1);
  }

  const sleepHours = getSleepHours(profile.sleepTime, profile.wakeTime);
  if (sleepHours < 6) {
    pushReason("vata", "Short sleep duration", 2);
    pushReason("pitta", "Sleep deprivation with heat/stress tendency", 1);
  } else if (sleepHours > 9) {
    pushReason("kapha", "Long sleep duration", 2);
  }

  const conditionSet = new Set(profile.conditions);
  if (conditionSet.has("Anxiety") || conditionSet.has("Insomnia")) pushReason("vata", "Anxiety/insomnia profile", 2);
  if (conditionSet.has("Hypertension")) pushReason("pitta", "Hypertension profile", 2);
  if (conditionSet.has("PCOS") || conditionSet.has("Thyroid") || conditionSet.has("Obesity")) pushReason("kapha", "Hormonal/metabolic profile", 2);
  if (conditionSet.has("Depression (mild)")) pushReason("kapha", "Low mood and heaviness profile", 1);
  if (conditionSet.has("Back pain") || conditionSet.has("Arthritis")) {
    pushReason("vata", "Joint/pain profile", 1);
  }
  if (conditionSet.has("Asthma")) pushReason("kapha", "Respiratory congestion profile", 1);

  const symptomSet = new Set(profile.symptoms);
  if (symptomSet.has("Dry skin/lips") || symptomSet.has("Gas/bloating")) pushReason("vata", "Dryness/bloating symptom pattern", 2);
  if (symptomSet.has("Acidity/heartburn") || symptomSet.has("Excess sweating/heat")) pushReason("pitta", "Heat/acidity symptom pattern", 2);
  if (symptomSet.has("Water retention") || symptomSet.has("Sugar cravings")) pushReason("kapha", "Water retention or sweet craving pattern", 2);
  if (symptomSet.has("Brain fog")) pushReason("kapha", "Brain fog/sluggishness symptom", 1);
  if (symptomSet.has("Joint stiffness")) pushReason("vata", "Joint stiffness symptom", 1);
  if (symptomSet.has("Frequent headaches")) {
    pushReason("vata", "Headache stress/sensitivity symptom", 1);
    pushReason("pitta", "Headache heat/tension symptom", 1);
  }

  const sorted = Object.entries(score).sort((a, b) => b[1] - a[1]);
  const dominant = sorted[0][0];
  const secondary = sorted[1][0];
  const confidence = calculateConfidence(sorted);
  const recommendations = getRecommendations(dominant, profile, score);

  return {
    score,
    reasons,
    dominant,
    secondary,
    confidence,
    recommendations
  };
}

function getRecommendations(dominant, profile, score) {
  const base = {
    vata: {
      morning: [
        "Wake by 6:00-6:30 AM and avoid phone for first 30 minutes",
        "5 minutes deep breathing + 10 minutes gentle stretching",
        "Abhyanga (warm sesame oil self-massage) 3x/week"
      ],
      water: "2.2-2.8 L/day, mostly warm water or herbal infusions",
      herbs: ["Ashwagandha (night, if suitable)", "Brahmi for calm focus", "Saunf + jeera warm water after meals"],
      yoga: ["Cat-Cow", "Child's Pose", "Forward Fold", "Nadi Shodhana", "Yoga Nidra 10 min"],
      sleep: [
        "Fixed bedtime before 10:30 PM",
        "No caffeine after 2 PM",
        "Warm shower and low light 1 hour before sleep"
      ],
      food: [
        "Warm, freshly cooked meals at regular times",
        "Include healthy fats (ghee, soaked nuts)",
        "Reduce raw/cold/dry snacks"
      ]
    },
    pitta: {
      morning: [
        "Wake by 5:45-6:15 AM and start with cooling breath",
        "10 minutes mindful walk in fresh air",
        "Short gratitude/journaling to reduce irritability"
      ],
      water: "2.5-3.2 L/day with room-temperature water",
      herbs: ["Amla", "Guduchi", "Coriander-fennel infusion"],
      yoga: ["Moon Salutation", "Twists", "Seated forward bend", "Sheetali breath", "Bhramari"],
      sleep: [
        "Sleep by 10:30-11:00 PM",
        "Avoid spicy/heavy dinner late night",
        "Digital detox 45 minutes before bed"
      ],
      food: [
        "Favor cooling foods (cucumber, gourds, coconut water)",
        "Limit very spicy, fried, and acidic foods",
        "Maintain meal regularity to avoid over-hunger"
      ]
    },
    kapha: {
      morning: [
        "Wake early by 5:30-6:00 AM",
        "15-20 minutes brisk movement before breakfast",
        "Dry brushing or vigorous self-massage"
      ],
      water: "2.0-2.6 L/day, warm water in small frequent sips",
      herbs: ["Trikatu (if suitable)", "Tulsi ginger tea", "Cinnamon-fennel tea"],
      yoga: ["Surya Namaskar", "Chair pose", "Warrior sequence", "Kapalabhati (if suitable)", "Dynamic flow"],
      sleep: [
        "Avoid daytime naps",
        "Keep bedtime around 10:30 PM",
        "Light dinner at least 2.5-3 hours before bed"
      ],
      food: [
        "Prefer warm, light, spiced meals",
        "Reduce sugar, dairy excess, and deep-fried foods",
        "Include legumes, millets, steamed vegetables"
      ]
    }
  }[dominant];

  if (profile.goal === "Better sleep") {
    base.sleep.push("Set a strict sleep-wake alarm schedule for 21 days");
  }
  if (profile.goal === "Weight management") {
    base.food.push("Keep dinner smallest meal and track weekly waist changes");
  }
  if (profile.stressLevel >= 7) {
    base.morning.push("Add 8 minutes guided meditation after breathing");
  }
  if (profile.conditions.includes("Diabetes")) {
    base.food.push("Prefer low glycemic meals and consistent meal timing");
  }
  if (profile.conditions.includes("Hypertension")) {
    base.food.push("Limit excess salt and packaged snacks");
  }
  if (profile.conditions.includes("PCOS")) {
    base.food.push("Prioritize protein + fiber at each major meal");
  }
  if (profile.screenTime > 9) {
    base.sleep.push("Stop screens 60 minutes before bed and use warm light only");
  }
  if (profile.exerciseMinutes < 20) {
    base.morning.push("Add 20-minute brisk walk after sunrise daily");
  }
  if (profile.substanceUse !== "none") {
    base.sleep.push("Keep at least 3 alcohol/smoke-free days each week");
  }
  if (profile.mealTiming === "irregular") {
    base.food.push("Fix 3 meal slots and keep timing stable for 2 weeks");
  }

  return base;
}

function renderResults({ profile, analysis }) {
  const doshaLabel = capitalize(analysis.dominant);
  const secondaryLabel = capitalize(analysis.secondary);
  const confidencePct = Math.round(analysis.confidence * 100);
  const sleepHours = getSleepHours(profile.sleepTime, profile.wakeTime).toFixed(1);
  const conditionText = profile.conditions.length ? profile.conditions.join(", ") : "None selected";
  const symptomText = profile.symptoms.length ? profile.symptoms.join(", ") : "None selected";

  resultSummary.innerHTML = `
    <div class="dominant">Predicted Dominant Imbalance: ${doshaLabel}</div>
    <p><strong>Secondary tendency:</strong> ${secondaryLabel}</p>
    <p><strong>Confidence:</strong> ${confidencePct}% (rule-based estimate)</p>
    <p><strong>Tracked conditions:</strong> ${conditionText}</p>
    <p><strong>Current symptoms:</strong> ${symptomText}</p>
    <p><strong>Sleep duration:</strong> ${sleepHours} hours</p>
    <p class="muted">This is a wellness support estimate and not a medical diagnosis.</p>
  `;

  const cards = [
    { title: "Morning Routine", items: analysis.recommendations.morning },
    { title: "Water Intake", items: [analysis.recommendations.water] },
    { title: "Simple Herbs", items: analysis.recommendations.herbs },
    { title: "Basic Yoga", items: analysis.recommendations.yoga },
    { title: "Sleep Correction", items: analysis.recommendations.sleep },
    { title: "Food Guidance", items: analysis.recommendations.food }
  ];

  recommendationCards.innerHTML = cards
    .map(
      (card) => `
      <article class="recommend-card">
        <h4>${card.title}</h4>
        <ul>${card.items.map((item) => `<li>${item}</li>`).join("")}</ul>
      </article>
    `
    )
    .join("");

  geminiOutput.textContent = "";
}

async function onGeminiEnhance() {
  if (!latestAnalysis) {
    geminiOutput.textContent = "Run an assessment first.";
    return;
  }

  if (!GEMINI_API_KEY) {
    geminiOutput.textContent = "Set GEMINI_API_KEY in app.js first.";
    return;
  }

  geminiOutput.textContent = "Generating Gemini response...";

  const payload = {
    contents: [
      {
        parts: [
          {
            text: buildGeminiPrompt(latestAnalysis)
          }
        ]
      }
    ],
    generationConfig: {
      temperature: 0.7,
      maxOutputTokens: 600
    }
  };

  try {
    const response = await fetch(
      `https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=${GEMINI_API_KEY}`,
      {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      }
    );

    if (!response.ok) {
      throw new Error(`Gemini request failed: ${response.status}`);
    }

    const data = await response.json();
    const text =
      data?.candidates?.[0]?.content?.parts?.[0]?.text ||
      "No output returned by Gemini.";
    geminiOutput.textContent = text;
  } catch (error) {
    geminiOutput.textContent = `Gemini error: ${error.message}`;
  }
}

function buildGeminiPrompt({ profile, analysis }) {
  return [
    "You are an Ayurvedic lifestyle coach AI for AyurWell.",
    "Create safe, simple, practical recommendations with morning routine, hydration, herbs, yoga, sleep, and food.",
    "User profile:",
    JSON.stringify(profile, null, 2),
    "Rule-based analysis:",
    JSON.stringify(analysis, null, 2),
    "Constraints:",
    "- Keep language clear and non-medical.",
    "- Include a caution that chronic conditions need doctor guidance.",
    "- Format in sections with bullet points."
  ].join("\n");
}

async function startPostureCamera() {
  if (postureRunning) return;

  if (!window.Pose || !window.Camera) {
    setPoseStatus("MediaPipe failed to load. Check internet and reload.", true);
    return;
  }

  if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
    setPoseStatus("Camera API not available in this browser.", true);
    return;
  }

  try {
    if (!poseEstimator) {
      poseEstimator = new window.Pose({
        locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`
      });
      poseEstimator.setOptions({
        modelComplexity: 1,
        smoothLandmarks: true,
        enableSegmentation: false,
        minDetectionConfidence: 0.6,
        minTrackingConfidence: 0.6
      });
      poseEstimator.onResults(onPoseResults);
    }

    setPoseStatus("Starting camera...");
    poseCamera = new window.Camera(postureVideo, {
      onFrame: async () => {
        if (poseEstimator) {
          await poseEstimator.send({ image: postureVideo });
        }
      },
      width: 960,
      height: 540
    });

    await poseCamera.start();
    postureRunning = true;
    setPoseStatus("Camera is live. Hold your pose and follow cues.");
    ensurePostureCanvasSize();
  } catch (error) {
    setPoseStatus(`Could not start camera: ${error.message}`, true);
  }
}

function stopPostureCamera() {
  if (poseCamera && typeof poseCamera.stop === "function") {
    poseCamera.stop();
  }

  const stream = postureVideo.srcObject;
  if (stream && stream.getTracks) {
    stream.getTracks().forEach((track) => track.stop());
  }
  postureVideo.srcObject = null;

  postureRunning = false;
  poseScore.textContent = "0";
  poseCues.innerHTML = "<li>Start camera and stand fully visible.</li>";
  setPoseStatus("Camera is off.");
  postureCtx.clearRect(0, 0, postureCanvas.width, postureCanvas.height);
}

function onPoseResults(results) {
  ensurePostureCanvasSize();

  postureCtx.save();
  postureCtx.clearRect(0, 0, postureCanvas.width, postureCanvas.height);
  postureCtx.drawImage(results.image, 0, 0, postureCanvas.width, postureCanvas.height);

  if (results.poseLandmarks && results.poseLandmarks.length) {
    if (window.drawConnectors && window.POSE_CONNECTIONS) {
      window.drawConnectors(postureCtx, results.poseLandmarks, window.POSE_CONNECTIONS, {
        color: "#36c48a",
        lineWidth: 3
      });
    }
    if (window.drawLandmarks) {
      window.drawLandmarks(postureCtx, results.poseLandmarks, {
        color: "#ffd76b",
        lineWidth: 1,
        radius: 2
      });
    }

    const analysis = analyzePosture(results.poseLandmarks, targetPoseSelect.value);
    renderPoseFeedback(analysis);
  } else {
    renderPoseFeedback({
      score: 0,
      status: "No full body detected.",
      cues: ["Step back so full body is visible from head to ankle."]
    });
  }

  postureCtx.restore();
}

function analyzePosture(landmarks, targetPose) {
  const visible = [11, 12, 13, 14, 15, 16, 23, 24, 27, 28].every(
    (idx) => landmarks[idx] && (landmarks[idx].visibility ?? 0.8) > 0.45
  );

  if (!visible) {
    return {
      score: 0,
      status: "Detection unstable.",
      cues: ["Face the camera and keep your full body in frame."]
    };
  }

  const ls = landmarks[11];
  const rs = landmarks[12];
  const le = landmarks[13];
  const re = landmarks[14];
  const lw = landmarks[15];
  const rw = landmarks[16];
  const lh = landmarks[23];
  const rh = landmarks[24];
  const la = landmarks[27];
  const ra = landmarks[28];
  const lear = landmarks[7];
  const rear = landmarks[8];

  const shoulderMid = midpoint(ls, rs);
  const hipMid = midpoint(lh, rh);
  const shoulderWidth = distance(ls, rs);
  const torsoLen = Math.max(distance(shoulderMid, hipMid), 0.001);
  const cues = [];
  let score = 100;

  const backLeanRatio = Math.abs(shoulderMid.x - hipMid.x) / torsoLen;
  if (backLeanRatio > 0.24) {
    cues.push("Straighten your back");
    score -= 30;
  }

  if (lear && rear) {
    const shoulderDrop = ((ls.y - lear.y) + (rs.y - rear.y)) / 2;
    if (shoulderDrop < 0.04) {
      cues.push("Relax shoulders");
      score -= 18;
    }
  }

  if (targetPose === "raised_arms") {
    const leftArmUp = lw.y < ls.y - 0.04;
    const rightArmUp = rw.y < rs.y - 0.04;
    if (!leftArmUp && !rightArmUp) {
      cues.push("Raise both arms slightly");
      score -= 28;
    } else if (!leftArmUp) {
      cues.push("Raise your left arm slightly");
      score -= 20;
    } else if (!rightArmUp) {
      cues.push("Raise your right arm slightly");
      score -= 20;
    }

    const elbowsHigh = le.y < ls.y + 0.05 && re.y < rs.y + 0.05;
    if (!elbowsHigh) {
      cues.push("Lift elbows and lengthen through fingertips");
      score -= 12;
    }
  }

  if (targetPose === "mountain") {
    const stanceRatio = distance(la, ra) / Math.max(shoulderWidth, 0.001);
    if (stanceRatio < 0.65) {
      cues.push("Keep feet hip-width apart");
      score -= 15;
    }
    if (stanceRatio > 1.4) {
      cues.push("Bring feet a little closer");
      score -= 10;
    }
    const armsNeutral = Math.abs(lw.y - lh.y) < 0.12 && Math.abs(rw.y - rh.y) < 0.12;
    if (!armsNeutral) {
      cues.push("Relax your arms by your sides");
      score -= 10;
    }
  }

  if (targetPose === "warrior2") {
    const stanceRatio = distance(la, ra) / Math.max(shoulderWidth, 0.001);
    if (stanceRatio < 1.55) {
      cues.push("Widen your stance");
      score -= 18;
    }

    const horizontalArms =
      Math.abs(lw.y - ls.y) < 0.09 &&
      Math.abs(rw.y - rs.y) < 0.09 &&
      Math.abs(le.y - ls.y) < 0.09 &&
      Math.abs(re.y - rs.y) < 0.09;
    if (!horizontalArms) {
      cues.push("Extend arms parallel to the floor");
      score -= 20;
    }

    const leftKneeAngle = jointAngle(lh, landmarks[25], la);
    const rightKneeAngle = jointAngle(rh, landmarks[26], ra);
    if (leftKneeAngle > 155 && rightKneeAngle > 155) {
      cues.push("Bend your front knee slightly");
      score -= 12;
    }
  }

  score = Math.max(0, Math.round(score));
  const status =
    score >= 86
      ? "Great posture. Hold and breathe."
      : score >= 66
      ? "Good posture. Apply the corrections."
      : "Needs correction. Follow the cues.";

  return {
    score,
    status,
    cues: cues.length ? cues.slice(0, 4) : ["Great alignment. Maintain steady breathing."]
  };
}

function renderPoseFeedback(analysis) {
  poseScore.textContent = String(analysis.score);
  setPoseStatus(analysis.status);
  poseCues.innerHTML = analysis.cues.map((cue) => `<li>${cue}</li>`).join("");
}

function ensurePostureCanvasSize() {
  const width = postureVideo.videoWidth || postureVideo.clientWidth || 960;
  const height = postureVideo.videoHeight || postureVideo.clientHeight || 540;
  if (postureCanvas.width !== width || postureCanvas.height !== height) {
    postureCanvas.width = width;
    postureCanvas.height = height;
  }
}

function setPoseStatus(text, isError = false) {
  poseStatus.textContent = text;
  poseStatus.classList.toggle("error", isError);
}

function midpoint(a, b) {
  return { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 };
}

function distance(a, b) {
  const dx = a.x - b.x;
  const dy = a.y - b.y;
  return Math.sqrt(dx * dx + dy * dy);
}

function jointAngle(a, b, c) {
  if (!a || !b || !c) return 180;
  const ab = { x: a.x - b.x, y: a.y - b.y };
  const cb = { x: c.x - b.x, y: c.y - b.y };
  const dot = ab.x * cb.x + ab.y * cb.y;
  const mag = Math.sqrt(ab.x * ab.x + ab.y * ab.y) * Math.sqrt(cb.x * cb.x + cb.y * cb.y);
  if (!mag) return 180;
  const ratio = Math.max(-1, Math.min(1, dot / mag));
  return (Math.acos(ratio) * 180) / Math.PI;
}

function showView(name) {
  if (name !== "posture" && postureRunning) {
    stopPostureCamera();
  }
  Object.values(views).forEach((v) => v.classList.remove("active"));
  views[name].classList.add("active");
}

function setHomeIdentity() {
  if (!currentUser) return;
  welcomeTitle.textContent = `Hello ${currentUser.name}`;
}

function value(id) {
  return document.getElementById(id).value.trim();
}

function write(key, valueObj) {
  localStorage.setItem(key, JSON.stringify(valueObj));
}

function read(key, fallback) {
  try {
    const val = localStorage.getItem(key);
    return val ? JSON.parse(val) : fallback;
  } catch (_error) {
    return fallback;
  }
}

function calculateConfidence(sortedEntries) {
  const [top, second] = sortedEntries;
  const denom = Math.max(top[1], 1);
  return Math.min(0.95, 0.5 + (top[1] - second[1]) / (2 * denom));
}

function getSleepHours(sleep, wake) {
  const sleepMin = toMinutes(sleep);
  const wakeMin = toMinutes(wake);
  let diff = wakeMin - sleepMin;
  if (diff <= 0) diff += 24 * 60;
  return diff / 60;
}

function toMinutes(t) {
  const [h, m] = t.split(":").map(Number);
  return h * 60 + m;
}

function capitalize(s) {
  return s.charAt(0).toUpperCase() + s.slice(1);
}
