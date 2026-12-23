package com.example.flightlog.ui

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.foundation.text.KeyboardOptions
import androidx.compose.material.icons.Icons
import androidx.compose.material.icons.filled.ArrowBack
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.ui.Modifier
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.text.input.KeyboardType
import androidx.compose.ui.unit.dp
import com.example.flightlog.data.db.TariffEntity

@OptIn(ExperimentalMaterial3Api::class)
@Composable
fun SettingsScreen(
    currentTariff: TariffEntity,
    onSaveTariff: (TariffEntity) -> Unit,
    onBackClick: () -> Unit
) {
    var effectiveYear by rememberSaveable(currentTariff) { mutableIntStateOf(currentTariff.effectiveFromYear) }
    var effectiveMonth by rememberSaveable(currentTariff) { mutableIntStateOf(currentTariff.effectiveFromMonth) }

    var landRate by rememberSaveable(currentTariff) { mutableStateOf(currentTariff.landHourlyRate.toString()) }
    var seaRate by rememberSaveable(currentTariff) { mutableStateOf(currentTariff.seaHourlyRate.toString()) }
    var dutyRate by rememberSaveable(currentTariff) { mutableStateOf(currentTariff.dutyDayRate.toString()) }

    Scaffold(
        topBar = {
            TopAppBar(
                title = { Text("Настройки тарифов") },
                navigationIcon = {
                    IconButton(onClick = onBackClick) {
                        Icon(Icons.Default.ArrowBack, contentDescription = "Назад")
                    }
                },
                colors = TopAppBarDefaults.topAppBarColors(
                    containerColor = MaterialTheme.colorScheme.primaryContainer,
                    titleContentColor = MaterialTheme.colorScheme.onPrimaryContainer
                )
            )
        }
    ) { innerPadding ->
        Column(
            modifier = Modifier
                .fillMaxSize()
                .padding(innerPadding)
                .verticalScroll(rememberScrollState())
                .padding(16.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            val host = androidx.compose.ui.platform.LocalContext.current
            androidx.compose.material3.OutlinedButton(onClick = {
                val notes = runCatching { host.assets.open("updates.txt").bufferedReader().useLines { rows ->
                    rows.joinToString("\n\n") { it.replace('\t', '\n') }
                } }.getOrDefault("История недоступна в этой сборке.")
                android.app.AlertDialog.Builder(host).setTitle("История обновлений")
                    .setMessage(notes).setPositiveButton("Закрыть", null).show()
            }, modifier = Modifier.fillMaxWidth()) { Text("История обновлений") }
            Row(horizontalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = effectiveYear.toString(),
                    onValueChange = { effectiveYear = it.toIntOrNull() ?: effectiveYear },
                    label = { Text("Год ввода") },
                    modifier = Modifier.weight(1f),
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                )
                OutlinedTextField(
                    value = effectiveMonth.toString(),
                    onValueChange = { effectiveMonth = it.toIntOrNull() ?: effectiveMonth },
                    label = { Text("Месяц (1-12)") },
                    modifier = Modifier.weight(1f),
                    singleLine = true,
                    keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
                )
            }

            OutlinedTextField(
                value = landRate,
                onValueChange = { landRate = it },
                label = { Text("Оплата за час (земля), руб.") },
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
            )

            OutlinedTextField(
                value = seaRate,
                onValueChange = { seaRate = it },
                label = { Text("Оплата за час (море), руб.") },
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
            )

            OutlinedTextField(
                value = dutyRate,
                onValueChange = { dutyRate = it },
                label = { Text("Оплата за день дежурства, руб.") },
                modifier = Modifier.fillMaxWidth(),
                singleLine = true,
                keyboardOptions = KeyboardOptions(keyboardType = KeyboardType.Number)
            )

            Text(
                text = "Примечание: Тарифы устанавливаются без вычета НДФЛ, но все расчеты выполняются с автовычетом 13% НДФЛ.",
                style = MaterialTheme.typography.bodySmall,
                color = MaterialTheme.colorScheme.onSurfaceVariant
            )

            Spacer(modifier = Modifier.height(16.dp))

            Button(
                onClick = {
                    val updated = TariffEntity(
                        effectiveFromYear = effectiveYear,
                        effectiveFromMonth = effectiveMonth,
                        landHourlyRate = landRate.toDoubleOrNull() ?: currentTariff.landHourlyRate,
                        seaHourlyRate = seaRate.toDoubleOrNull() ?: currentTariff.seaHourlyRate,
                        dutyDayRate = dutyRate.toDoubleOrNull() ?: currentTariff.dutyDayRate
                    )
                    onSaveTariff(updated)
                    onBackClick()
                },
                modifier = Modifier.fillMaxWidth()
            ) {
                Text("Сохранить тариф", fontWeight = FontWeight.Bold)
            }
        }
    }
}
