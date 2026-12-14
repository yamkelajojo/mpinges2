package com.mpinge.boutique.ui.auth

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.ButtonDefaults
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.input.ImeAction
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.mpinge.boutique.data.session.AuthSession
import com.mpinge.boutique.design.MpingeColors
import com.mpinge.boutique.design.MpingeDimens

@Composable
fun AuthScreen(
    session: AuthSession,
    onAuthenticated: () -> Unit,
    initialRegister: Boolean = false,
) {
    val viewModel: AuthViewModel = remember { AuthViewModel(session) }
    val state = viewModel.state.collectAsState().value

    var registering by remember { mutableStateOf(initialRegister) }
    var name by remember { mutableStateOf("") }
    var email by remember { mutableStateOf("") }
    var phone by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }

    if (state is AuthState.Success) {
        onAuthenticated()
    }

    Column(
        modifier = Modifier
            .fillMaxSize()
            .verticalScroll(rememberScrollState())
            .padding(horizontal = MpingeDimens.Gutter)
            .padding(top = 72.dp, bottom = 32.dp),
        verticalArrangement = Arrangement.spacedBy(14.dp),
    ) {
        Text(
            text = if (registering) "Join the House" else "Welcome back",
            style = MaterialTheme.typography.displayMedium,
            color = MpingeColors.Ink,
        )
        Text(
            text = if (registering) {
                "Create an account to keep your bag, orders and encrypted concierge in one place."
            } else {
                "Sign in to your Mpinge account."
            },
            style = MaterialTheme.typography.bodyLarge,
            color = MpingeColors.InkMuted,
        )

        if (registering) {
            OutlinedTextField(
                value = name,
                onValueChange = { name = it },
                label = { Text("Full name") },
                singleLine = true,
                modifier = Modifier.fillMaxWidth(),
            )
        }
        OutlinedTextField(
            value = email,
            onValueChange = { email = it },
            label = { Text("Email") },
            singleLine = true,
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Email, imeAction = ImeAction.Next),
            modifier = Modifier.fillMaxWidth(),
        )
        if (registering) {
            OutlinedTextField(
                value = phone,
                onValueChange = { phone = it },
                label = { Text("Phone (optional)") },
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Phone, imeAction = ImeAction.Next),
                modifier = Modifier.fillMaxWidth(),
            )
        }
        OutlinedTextField(
            value = password,
            onValueChange = { password = it },
            label = { Text(if (registering) "Password (min 10 characters)" else "Password") },
            singleLine = true,
            visualTransformation = PasswordVisualTransformation(),
            keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Password, imeAction = ImeAction.Done),
            modifier = Modifier.fillMaxWidth(),
        )

        if (state is AuthState.Failure) {
            Text(state.message, style = MaterialTheme.typography.bodyMedium, color = MpingeColors.RoseHover)
        }

        Button(
            modifier = Modifier.fillMaxWidth(),
            enabled = state !is AuthState.Submitting && email.isNotBlank() && password.isNotBlank() &&
                (!registering || name.isNotBlank()),
            onClick = {
                if (registering) viewModel.register(name, email, password, phone)
                else viewModel.login(email, password)
            },
            colors = ButtonDefaults.buttonColors(containerColor = MpingeColors.Rose),
        ) {
            if (state is AuthState.Submitting) {
                CircularProgressIndicator(
                    modifier = Modifier.padding(vertical = 2.dp),
                    color = MpingeColors.Surface,
                    strokeWidth = 2.dp,
                )
            } else {
                Text(if (registering) "Create account" else "Sign in")
            }
        }

        TextButton(onClick = {
            registering = !registering
            viewModel.reset()
        }) {
            Text(
                if (registering) "Already have an account? Sign in" else "New here? Create an account",
                color = MpingeColors.Rose,
            )
        }
    }
}
