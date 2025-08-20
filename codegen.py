from flask import Flask, request, jsonify
import json
import re
from flask_cors import CORS

app = Flask(__name__)
CORS(app)

class FlutterCodeGenerator:
    def __init__(self):
        self.imports = set()
        self.firebase_collections = []
        self.current_screen = ""
        self.has_api_calls = False
        self.used_interactions = set()
    
    def generate_app(self, app_json):
        """Generate complete Flutter app from JSON"""
        self.imports = {
            'package:flutter/material.dart',
            'package:firebase_core/firebase_core.dart'
        }
        
        app_data = app_json.get('app', {})
        firebase_config = app_data.get('firebase', {})
        
        if firebase_config.get('authEnabled'):
            self.imports.add('package:firebase_auth/firebase_auth.dart')
        
        if firebase_config.get('collections'):
            self.imports.add('package:cloud_firestore/cloud_firestore.dart')
            self.firebase_collections = firebase_config.get('collections', [])
        
        self.has_api_calls = self._has_api_calls(app_data)
        if self.has_api_calls:
            self.imports.add('package:http/http.dart as http')
            self.imports.add('dart:convert')
        
        # Generate main.dart
        main_code = self._generate_main(app_data)
        
        # Generate screens
        screens_code = {}
        for screen in app_data.get('screens', []):
            screen_name = self._to_class_name(screen['name'])
            screens_code[f"{screen_name.lower()}_screen.dart"] = self._generate_screen(screen, app_data)
        
        pubspec = self._generate_pubspec(app_data)
        constants_code = self._generate_constants(app_data)
        
        result = {
            'main.dart': main_code,
            'pubspec.yaml': pubspec,
            'lib/constants.dart': constants_code,
            **{f'lib/screens/{k}': v for k, v in screens_code.items()}
        }
        
        return result
    
    def _has_api_calls(self, app_data):
        """Check if any screen has API call interactions"""
        for screen in app_data.get('screens', []):
            for section in screen.get('sections', []):
                if self._check_component_for_api_calls(section):
                    return True
        return False
    
    def _check_component_for_api_calls(self, component):
        """Recursively check component for API calls"""
        interactions = component.get('interactions', {})
        for interaction in interactions.values():
            interaction_type = interaction.get('type')
            self.used_interactions.add(interaction_type)
            if interaction_type == 'api_call':
                return True
        
        for child in component.get('children', []) + component.get('components', []):
            if self._check_component_for_api_calls(child):
                return True
        
        return False
    
    def _generate_constants(self, app_data):
        """Generate constants file"""
        return """import 'package:flutter/material.dart';

class AppColors {
  static const Color primary = Color(0xFF6C63FF);
  static const Color secondary = Color(0xFFFF6B9D);
  static const Color background = Color(0xFFF8F9FF);
  static const Color surface = Color(0xFFFFFFFF);
  static const Color error = Color(0xFFFF5252);
}

class AppSizes {
  static const double paddingSmall = 8.0;
  static const double paddingMedium = 16.0;
  static const double paddingLarge = 24.0;
  static const double radiusMedium = 8.0;
  static const double iconMedium = 24.0;
}

class AppTextStyles {
  static const TextStyle heading1 = TextStyle(fontSize: 32, fontWeight: FontWeight.bold);
  static const TextStyle heading2 = TextStyle(fontSize: 24, fontWeight: FontWeight.bold);
  static const TextStyle body1 = TextStyle(fontSize: 16);
}"""
    
    def _generate_pubspec(self, app_data):
        """Generate pubspec.yaml"""
        dependencies = ['flutter:\n    sdk: flutter']
        
        if 'package:firebase_auth/firebase_auth.dart' in self.imports:
            dependencies.append('  firebase_auth: ^4.15.3')
        if 'package:firebase_core/firebase_core.dart' in self.imports:
            dependencies.append('  firebase_core: ^2.24.2')
        if 'package:cloud_firestore/cloud_firestore.dart' in self.imports:
            dependencies.append('  cloud_firestore: ^4.13.6')
        if self.has_api_calls:
            dependencies.append('  http: ^1.1.0')
        
        dependencies.extend([
            '  provider: ^6.1.1',
            '  shared_preferences: ^2.2.2',
            '  file_picker: ^6.1.1',
            '  image_picker: ^1.0.4',
            '  url_launcher: ^6.2.1'
        ])
        
        app_name = app_data.get('name', 'my_app').lower().replace(' ', '_')
        
        return f"""name: {app_name}
description: A Flutter app generated from JSON configuration.
version: 1.0.0+1

environment:
  sdk: '>=3.0.0 <4.0.0'

dependencies:
  {chr(10).join(dependencies)}

dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^3.0.0

flutter:
  uses-material-design: true"""
    
    def _generate_main(self, app_data):
        """Generate main.dart"""
        app_name = self._to_class_name(app_data.get('name', 'MyApp'))
        
        imports = self._generate_imports()
        imports += "\nimport 'constants.dart';"
        
        for screen in app_data.get('screens', []):
            screen_name = self._to_class_name(screen['name'])
            imports += f"\nimport 'screens/{screen_name.lower()}_screen.dart';"
        
        return f"""{imports}

void main() async {{
  WidgetsFlutterBinding.ensureInitialized();
  await Firebase.initializeApp();
  runApp({app_name}());
}}

class {app_name} extends StatelessWidget {{
  @override
  Widget build(BuildContext context) {{
    return MaterialApp(
      title: '{app_data.get('name', 'My App')}',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        primaryColor: AppColors.primary,
        colorScheme: ColorScheme.fromSeed(seedColor: AppColors.primary),
        useMaterial3: true,
      ),
      home: {self._to_class_name(app_data.get('screens', [{}])[0].get('name', 'Home'))}Screen(),
      routes: {{
{self._generate_routes(app_data.get('screens', []))}
      }},
    );
  }}
}}"""
    
    def _generate_screen(self, screen, app_data):
        """Generate screen file"""
        screen_name = self._to_class_name(screen['name'])
        
        imports = self._generate_imports()
        imports += "\nimport '../constants.dart';"
        
        return f"""{imports}

class {screen_name}Screen extends StatefulWidget {{
  @override
  State<{screen_name}Screen> createState() => _{screen_name}ScreenState();
}}

class _{screen_name}ScreenState extends State<{screen_name}Screen> {{
{self._generate_state_variables(screen)}

  @override
  Widget build(BuildContext context) {{
    return Scaffold(
{self._generate_scaffold_properties(screen)}
      body: {self._generate_screen_body(screen)},
    );
  }}

{self._generate_helper_methods(screen)}
}}"""
    
    def _generate_screen_body(self, screen):
        """Generate screen body"""
        sections = screen.get('sections', [])
        if not sections:
            return "const Center(child: Text('No content'))"
        
        body_content = []
        for section in sections:
            body_content.append(f"            {self._generate_component(section)},")
        
        if screen.get('scrollable', True):
            return f"""SafeArea(
        child: SingleChildScrollView(
          child: Column(
            children: [
{chr(10).join(body_content)}
            ],
          ),
        ),
      )"""
        else:
            return f"""SafeArea(
        child: Column(
          children: [
{chr(10).join(body_content)}
          ],
        ),
      )"""
    
    def _generate_component(self, component):
        """Generate Flutter widget from component"""
        comp_type = component.get('type', 'container')
        
        generators = {
            'container': self._generate_container,
            'text': self._generate_text,
            'button': self._generate_button,
            'image': self._generate_image,
            'input': self._generate_input,
            'row': self._generate_row,
            'column': self._generate_column,
            'list': self._generate_list,
            'card': self._generate_card,
            'checkbox': self._generate_checkbox,
            'switch': self._generate_switch,
            'slider': self._generate_slider,
            'dropdown': self._generate_dropdown,
            'progress': self._generate_progress,
            'icon': self._generate_icon,
            'divider': self._generate_divider,
            'spacer': self._generate_spacer,
            'grid': self._generate_grid,
            'tabs': self._generate_tabs,
            'appbar': self._generate_appbar,
            'bottomsheet': self._generate_bottomsheet,
            'dialog': self._generate_dialog
        }
        
        return generators.get(comp_type, self._generate_container)(component)
    
    def _generate_container(self, component):
        """Generate Container widget"""
        styling = component.get('styling', {})
        layout = component.get('layout', {})
        
        props = []
        if styling.get('width'):
            props.append(f"width: {self._parse_dimension(styling['width'])}")
        if styling.get('height'):
            props.append(f"height: {self._parse_dimension(styling['height'])}")
        
        padding = styling.get('padding', {})
        if any(padding.values()):
            props.append(f"padding: EdgeInsets.only(top: {padding.get('top', 0)}, bottom: {padding.get('bottom', 0)}, left: {padding.get('left', 0)}, right: {padding.get('right', 0)})")
        
        decoration_props = []
        if styling.get('backgroundColor'):
            decoration_props.append(f"color: Color({self._color_to_hex(styling['backgroundColor'])})")
        
        border = styling.get('border', {})
        if border.get('radius', 0) > 0:
            decoration_props.append(f"borderRadius: BorderRadius.circular({border.get('radius', 0)})")
        
        if decoration_props:
            props.append(f"decoration: BoxDecoration({', '.join(decoration_props)})")
        
        code = f"Container({', '.join(props)}"
        
        children = component.get('children', []) or component.get('components', [])
        if children:
            if layout.get('direction') == 'row':
                code += f", child: Row(children: [{self._generate_children_inline(children)}])"
            else:
                code += f", child: Column(children: [{self._generate_children_inline(children)}])"
        
        code += ")"
        return self._wrap_with_interactions(code, component.get('interactions', {}))
    
    def _generate_card(self, component):
        """Generate Card widget"""
        children = component.get('children', []) or component.get('components', [])
        child_content = self._generate_children_inline(children) if children else "Text('Card Content')"
        
        return f"Card(child: Padding(padding: EdgeInsets.all(16), child: Column(children: [{child_content}])))"
    
    def _generate_checkbox(self, component):
        """Generate Checkbox widget"""
        props = component.get('properties', {})
        return f"""CheckboxListTile(
        title: Text('{props.get('label', 'Checkbox')}'),
        value: _checkboxValue,
        onChanged: (value) => setState(() => _checkboxValue = value ?? false),
      )"""
    
    def _generate_switch(self, component):
        """Generate Switch widget"""
        props = component.get('properties', {})
        return f"""SwitchListTile(
        title: Text('{props.get('label', 'Switch')}'),
        value: _switchValue,
        onChanged: (value) => setState(() => _switchValue = value),
      )"""
    
    def _generate_slider(self, component):
        """Generate Slider widget"""
        props = component.get('properties', {})
        return f"""Column(children: [
        Text('{props.get('label', 'Slider')}: ${{_sliderValue.round()}}'),
        Slider(
          value: _sliderValue,
          min: {props.get('min', 0)},
          max: {props.get('max', 100)},
          onChanged: (value) => setState(() => _sliderValue = value),
        ),
      ])"""
    
    def _generate_dropdown(self, component):
        """Generate DropdownButton widget"""
        props = component.get('properties', {})
        options = props.get('options', ['Option 1', 'Option 2'])
        
        return f"""DropdownButtonFormField<String>(
        value: _dropdownValue,
        decoration: InputDecoration(labelText: '{props.get('label', 'Select')}'),
        items: {options}.map((String value) {{
          return DropdownMenuItem(value: value, child: Text(value));
        }}).toList(),
        onChanged: (value) => setState(() => _dropdownValue = value),
      )"""
    
    def _generate_progress(self, component):
        """Generate Progress indicator"""
        props = component.get('properties', {})
        progress_type = props.get('type', 'linear')
        
        if progress_type == 'circular':
            return "const CircularProgressIndicator()"
        else:
            return f"LinearProgressIndicator(value: {props.get('value', 'null')})"
    
    def _generate_icon(self, component):
        """Generate Icon widget"""
        props = component.get('properties', {})
        styling = component.get('styling', {})
        
        icon_props = []
        if styling.get('size'):
            icon_props.append(f"size: {styling['size']}")
        if styling.get('color'):
            icon_props.append(f"color: Color({self._color_to_hex(styling['color'])})")
        
        props_str = ', '.join(icon_props)
        return f"Icon(Icons.{props.get('name', 'star')}, {props_str})"
    
    def _generate_divider(self, component):
        """Generate Divider widget"""
        styling = component.get('styling', {})
        if styling.get('thickness'):
            return f"Divider(thickness: {styling['thickness']})"
        return "const Divider()"
    
    def _generate_spacer(self, component):
        """Generate Spacer widget"""
        styling = component.get('styling', {})
        size = styling.get('size', 8)
        return f"SizedBox(height: {size})"
    
    def _generate_grid(self, component):
        """Generate GridView widget"""
        props = component.get('properties', {})
        return f"""GridView.builder(
        shrinkWrap: true,
        gridDelegate: SliverGridDelegateWithFixedCrossAxisCount(crossAxisCount: {props.get('columns', 2)}),
        itemCount: {props.get('itemCount', 4)},
        itemBuilder: (context, index) => Card(child: Center(child: Text('Item $index'))),
      )"""
    
    def _generate_tabs(self, component):
        """Generate TabBar widget"""
        props = component.get('properties', {})
        tabs = props.get('tabs', ['Tab 1', 'Tab 2'])
        
        tab_widgets = ', '.join([f"Tab(text: '{tab}')" for tab in tabs])
        tab_views = ', '.join([f"Center(child: Text('{tab} Content'))" for tab in tabs])
        
        return f"""DefaultTabController(
        length: {len(tabs)},
        child: Column(children: [
          TabBar(tabs: [{tab_widgets}]),
          Expanded(child: TabBarView(children: [{tab_views}])),
        ]),
      )"""
    
    def _generate_appbar(self, component):
        """Generate AppBar widget"""
        props = component.get('properties', {})
        return f"AppBar(title: Text('{props.get('title', 'App Bar')}'), centerTitle: true)"
    
    def _generate_bottomsheet(self, component):
        """Generate BottomSheet trigger"""
        return """ElevatedButton(
        onPressed: () => _showBottomSheet(),
        child: const Text('Show Bottom Sheet'),
      )"""
    
    def _generate_dialog(self, component):
        """Generate Dialog trigger"""
        return """ElevatedButton(
        onPressed: () => _showDialog(),
        child: const Text('Show Dialog'),
      )"""
    
    def _generate_text(self, component):
        """Generate Text widget"""
        props = component.get('properties', {})
        styling = component.get('styling', {})
        
        text = props.get('text', 'Text')
        style_props = []
        
        if styling.get('fontSize'):
            style_props.append(f"fontSize: {styling['fontSize']}")
        if styling.get('textColor'):
            style_props.append(f"color: Color({self._color_to_hex(styling['textColor'])})")
        if styling.get('fontWeight') and styling['fontWeight'] != 'normal':
            style_props.append(f"fontWeight: FontWeight.{styling['fontWeight']}")
        
        if style_props:
            return f"Text('{text}', style: TextStyle({', '.join(style_props)}))"
        return f"const Text('{text}')"
    
    def _generate_button(self, component):
        """Generate Button widget"""
        props = component.get('properties', {})
        interactions = component.get('interactions', {})
        
        text = props.get('text', 'Button')
        on_pressed = "null"
        
        if interactions.get('onTap'):
            on_pressed = f"() => {self._generate_interaction(interactions['onTap'])}"
        
        return f"ElevatedButton(onPressed: {on_pressed}, child: Text('{text}'))"
    
    def _generate_image(self, component):
        """Generate Image widget"""
        props = component.get('properties', {})
        src = props.get('src', '')
        
        if src.startswith('http'):
            return f"Image.network('{src}', fit: BoxFit.cover)"
        return f"Image.asset('{src}', fit: BoxFit.cover)"
    
    def _generate_input(self, component):
        """Generate TextFormField widget"""
        props = component.get('properties', {})
        
        decoration_props = []
        if props.get('placeholder'):
            decoration_props.append(f"hintText: '{props['placeholder']}'")
        if props.get('label'):
            decoration_props.append(f"labelText: '{props['label']}'")
        
        if decoration_props:
            return f"TextFormField(decoration: InputDecoration({', '.join(decoration_props)}))"
        return "const TextFormField()"
    
    def _generate_row(self, component):
        """Generate Row widget"""
        children = component.get('children', []) or component.get('components', [])
        return f"Row(children: [{self._generate_children_inline(children)}])"
    
    def _generate_column(self, component):
        """Generate Column widget"""
        children = component.get('children', []) or component.get('components', [])
        return f"Column(children: [{self._generate_children_inline(children)}])"
    
    def _generate_list(self, component):
        """Generate ListView widget"""
        props = component.get('properties', {})
        return f"""Expanded(
        child: ListView.builder(
          itemCount: {props.get('itemCount', 10)},
          itemBuilder: (context, index) => ListTile(title: Text('Item $index')),
        ),
      )"""
    
    def _generate_children_inline(self, children):
        """Generate children widgets inline"""
        return ', '.join([self._generate_component(child) for child in children])
    
    def _wrap_with_interactions(self, widget_code, interactions):
        """Wrap widget with GestureDetector"""
        if not interactions:
            return widget_code
        
        gesture_props = []
        if interactions.get('onTap'):
            gesture_props.append(f"onTap: () => {self._generate_interaction(interactions['onTap'])}")
        
        if gesture_props:
            return f"GestureDetector({', '.join(gesture_props)}, child: {widget_code})"
        
        return widget_code
    
    def _generate_interaction(self, interaction):
        """Generate interaction code"""
        action_type = interaction.get('type', '')
        
        action_map = {
            'navigate': lambda: f"Navigator.pushNamed(context, '/{interaction.get('target', '')}')",
            'firebase_query': lambda: f"_performFirebaseQuery('{interaction.get('collection', '')}')",
            'api_call': lambda: f"_makeApiCall('{interaction.get('url', '')}')",
            'show_snackbar': lambda: f"_showSnackbar('{interaction.get('message', '')}')",
            'file_picker': lambda: "_pickFile()",
            'camera': lambda: "_openCamera()",
            'share': lambda: f"_shareContent('{interaction.get('content', '')}')",
            'url_launcher': lambda: f"_launchUrl('{interaction.get('url', '')}')",
            'local_storage': lambda: f"_saveToStorage('{interaction.get('key', '')}', '{interaction.get('value', '')}')",
            'copy_clipboard': lambda: f"_copyToClipboard('{interaction.get('text', '')}')",
            'show_dialog': lambda: "_showDialog()",
            'show_bottomsheet': lambda: "_showBottomSheet()"
        }
        
        return action_map.get(action_type, lambda: "{}")()
    
    def _generate_imports(self):
        """Generate import statements"""
        return "\n".join([f"import '{imp}';" for imp in sorted(self.imports)])
    
    def _generate_routes(self, screens):
        """Generate route map"""
        routes = []
        for screen in screens:
            screen_name = self._to_class_name(screen['name'])
            routes.append(f"        '/{screen['name'].lower()}': (context) => {screen_name}Screen()")
        return ",\n".join(routes)
    
    def _generate_scaffold_properties(self, screen):
        """Generate scaffold properties"""
        props = []
        if screen.get('backgroundColor'):
            props.append(f"      backgroundColor: Color({self._color_to_hex(screen['backgroundColor'])})")
        
        if screen.get('showAppBar', False):
            app_bar_title = screen.get('title', screen.get('name', 'Screen'))
            props.append(f"      appBar: AppBar(title: Text('{app_bar_title}'))")
        
        return ',\n'.join(props) + (',\n' if props else '')
    
    def _generate_state_variables(self, screen):
        """Generate state variables"""
        return """  bool _isLoading = false;
  bool _checkboxValue = false;
  bool _switchValue = false;
  double _sliderValue = 50.0;
  String? _dropdownValue;
  final TextEditingController _controller = TextEditingController();"""
    
    def _generate_helper_methods(self, screen):
        """Generate helper methods"""
        return """
  void _showSnackbar(String message) {
    ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(message)));
  }

  void _showDialog() {
    showDialog(context: context, builder: (context) => AlertDialog(
      title: const Text('Dialog'), content: const Text('Dialog content'),
      actions: [TextButton(onPressed: () => Navigator.pop(context), child: const Text('OK'))],
    ));
  }

  void _showBottomSheet() {
    showModalBottomSheet(context: context, builder: (context) => Container(
      padding: const EdgeInsets.all(16), child: const Text('Bottom Sheet Content'),
    ));
  }

  Future<void> _makeApiCall(String url) async {
    // API call implementation
    _showSnackbar('API call to: $url');
  }

  Future<void> _performFirebaseQuery(String collection) async {
    // Firebase query implementation
    _showSnackbar('Firebase query: $collection');
  }

  @override
  void dispose() {
    _controller.dispose();
    super.dispose();
  }"""
    
    def _to_class_name(self, name):
        """Convert to PascalCase"""
        return ''.join(word.capitalize() for word in re.sub(r'[^a-zA-Z0-9]', ' ', name).split())
    
    def _color_to_hex(self, color):
        """Convert color to hex"""
        if color.startswith('#'):
            return f"0xFF{color[1:].upper()}"
        return "0xFF000000"
    
    def _parse_dimension(self, dimension):
        """Parse dimension value"""
        if isinstance(dimension, str):
            if dimension.endswith('%'):
                return f"MediaQuery.of(context).size.width * {float(dimension[:-1]) / 100}"
            elif dimension == 'auto':
                return "null"
            elif dimension.endswith('px'):
                return dimension[:-2]
        return str(dimension)


# Flask endpoints remain the same
@app.route('/generate', methods=['POST'])
def generate_code():
    try:
        print("=== DEBUG: Starting generation ===")
        json_data = request.get_json()
        print(f"Received JSON keys: {list(json_data.keys()) if json_data else 'None'}")
        
        if not json_data or 'app' not in json_data:
            print("ERROR: Missing app data")
            return jsonify({'error': 'Invalid JSON structure'}), 400
        
        print("Creating generator...")
        generator = FlutterCodeGenerator()
        
        print("Generating app...")
        generated_code = generator.generate_app(json_data)
        
        print(f"Generated {len(generated_code)} files")
        return jsonify({
            'success': True,
            'files': generated_code,
            'message': 'Flutter app generated successfully'
        })
    
    except Exception as e:
        print(f"ERROR: {str(e)}")
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/validate', methods=['POST'])
def validate_json():
    try:
        json_data = request.get_json()
        if not json_data or 'app' not in json_data:
            return jsonify({'valid': False, 'error': 'Missing app data'})
        
        app_data = json_data['app']
        if not app_data.get('name') or not app_data.get('screens'):
            return jsonify({'valid': False, 'error': 'Missing name or screens'})
        
        return jsonify({'valid': True, 'message': 'Valid JSON structure'})
    
    except Exception as e:
        return jsonify({'valid': False, 'error': str(e)}), 500

@app.route('/health', methods=['GET'])
def health_check():
    return jsonify({'status': 'healthy', 'service': 'Enhanced Flutter Generator', 'version': '3.0.0'})

if __name__ == '__main__':
    import os
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)